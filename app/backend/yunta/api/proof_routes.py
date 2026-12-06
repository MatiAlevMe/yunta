"""Contratos HTTP para la emisión y validación de Proof con QR o código manual."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import SecretStr

from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.services import proof_challenges

router = APIRouter(prefix="/api/proof/{assignment_id}", tags=["proof"])


class ChallengeRequest(StrictRequest):
    kind: Literal["CHECKIN", "CHECKOUT"]


class ChallengeValidationRequest(ChallengeRequest):
    method: Literal["QR", "MANUAL"]
    credential: SecretStr


class IssuedChallenge(ChallengeRequest):
    challenge_id: str
    expires_at: datetime
    qr_payload: str
    manual_code: str


class VerifiedChallenge(StrictRequest):
    challenge_id: str
    status: Literal["VERIFIED"]
    verified_at: datetime
    proof: dict


class RevokedChallenge(StrictRequest):
    challenge_id: str
    status: Literal["REVOKED"]
    revoked_at: datetime


@router.post("/challenges", status_code=201, response_model=IssuedChallenge,
             operation_id="issue_proof_challenge")
def issue_challenge(assignment_id: str, body: ChallengeRequest, request: Request, response: Response,
                    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
                    conn=Depends(get_db), clock=Depends(get_clock)):
    response.headers["Cache-Control"] = "no-store"
    return proof_challenges.issue(conn, clock, request.app.state.settings, tenant_id=session.tenant_id,
                                  assignment_id=assignment_id, actor_id=session.actor_id,
                                  actor_role=session.role, kind=body.kind)


@router.post("/challenges/{challenge_id}/validate", response_model=VerifiedChallenge,
             operation_id="validate_proof_challenge")
def validate_challenge(assignment_id: str, challenge_id: str, body: ChallengeValidationRequest,
                       request: Request, session=Depends(require_role("WORKER")),
                       conn=Depends(get_db), clock=Depends(get_clock)):
    return proof_challenges.validate(conn, clock, request.app.state.settings, tenant_id=session.tenant_id,
                                     assignment_id=assignment_id, challenge_id=challenge_id,
                                     worker_id=session.actor_id, kind=body.kind, method=body.method,
                                     credential=body.credential.get_secret_value())


@router.post("/challenges/{challenge_id}/revoke", response_model=RevokedChallenge,
             operation_id="revoke_proof_challenge")
def revoke_challenge(assignment_id: str, challenge_id: str,
                     session=Depends(require_role("CONTRACTOR", "SYSTEM")),
                     conn=Depends(get_db), clock=Depends(get_clock)):
    return proof_challenges.revoke(conn, clock, tenant_id=session.tenant_id, assignment_id=assignment_id,
                                   challenge_id=challenge_id, actor_id=session.actor_id, actor_role=session.role)
