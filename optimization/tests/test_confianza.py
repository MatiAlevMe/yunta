from datetime import datetime, timedelta, timezone
import unittest

from yunta_confianza import (
    ConfidenceConflict, EvidenceRecord, Evaluation, NormativeQuery, ProofEvent, SourceRef,
    apply_proof_event, build_trust_card, correct_evidence, evaluation_aggregates, evidence_state,
    expiry_alerts, initial_proof, normalize_croma_response,
)


BASE = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)


def source(expires=BASE + timedelta(days=90)):
    return SourceRef("SRC01", "CROMA", "Ley sintetica", "REF-01", "SYNTHETIC", BASE, BASE, expires,
                     scope="CL", version="v1")


def evidence(status="EVIDENCIA_REVISADA", until=BASE + timedelta(days=90), subject="C01"):
    return EvidenceRecord("EV01", "T01", "CONTRACTOR", subject, "DOCUMENT_REVIEW", status,
                          source(expires=until), "FAENA_TERMS", "Condiciones declaradas", BASE,
                          BASE, until, "REV01")


class ConfidenceTest(unittest.TestCase):
    def test_evidence_expiry_alerts_and_correction_are_versioned(self):
        item = evidence(until=BASE + timedelta(days=10))
        self.assertEqual(evidence_state(item, as_of=BASE + timedelta(days=11)), "EXPIRED")
        self.assertEqual(expiry_alerts((item,), as_of=BASE), (("EV01", 30), ("EV01", 14)),)
        corrected = correct_evidence(item, new_summary="Condiciones revisadas", reason="fuente actualizada", reviewer_ref="REV02")
        self.assertEqual((corrected.version, corrected.supersedes_id, corrected.status), (2, "EV01", "REQUIERE_ACLARACION"))

    def test_proof_requires_checkin_checkout_and_two_acks_same_version(self):
        proof = initial_proof("AS01", "T01")
        proof = apply_proof_event(proof, ProofEvent("PE01", "T01", "AS01", "CONTRACTOR", "CHECKIN", BASE, BASE))
        proof = apply_proof_event(proof, ProofEvent("PE02", "T01", "AS01", "WORKER", "CHECKOUT", BASE + timedelta(hours=4), BASE + timedelta(hours=4)))
        with self.assertRaises(ConfidenceConflict):
            apply_proof_event(proof, ProofEvent("PE03", "T01", "AS01", "WORKER", "WORKER_ACK", BASE, BASE, summary_version=1))
        proof = apply_proof_event(proof, ProofEvent("PE03", "T01", "AS01", "WORKER", "WORKER_ACK", BASE + timedelta(hours=4), BASE + timedelta(hours=4), summary_version=2))
        self.assertEqual(proof.status, "AWAITING_ACK")
        proof = apply_proof_event(proof, ProofEvent("PE04", "T01", "AS01", "CONTRACTOR", "CONTRACTOR_ACK", BASE + timedelta(hours=4), BASE + timedelta(hours=4), summary_version=2))
        self.assertEqual(proof.status, "VERIFIED_BILATERAL")
        self.assertIs(apply_proof_event(proof, ProofEvent("PE04", "T01", "AS01", "CONTRACTOR", "CONTRACTOR_ACK", BASE + timedelta(hours=4), BASE + timedelta(hours=4), summary_version=2)), proof)

    def test_proof_dispute_and_tenant_isolation(self):
        proof = initial_proof("AS01", "T01")
        with self.assertRaises(ConfidenceConflict):
            apply_proof_event(proof, ProofEvent("PE01", "T02", "AS01", "WORKER", "CHECKIN", BASE, BASE))
        with self.assertRaises(ConfidenceConflict):
            apply_proof_event(proof, ProofEvent("PE02", "T01", "AS01", "WORKER", "DISPUTE", BASE, BASE))

    def test_evaluation_aggregation_excludes_unknown_small_disputed_and_withdrawn(self):
        items = tuple(Evaluation(f"EV{i:02d}", "T01", f"AS{i:02d}", "WORKER_TO_CONTRACTOR",
                                 (("schedule", "SI" if i < 5 else "NO"), ("pay", "NO_SE")), BASE,
                                 subject_id="C01")
                      for i in range(1, 7))
        current = items + (Evaluation("EV99", "T01", "AS99", "WORKER_TO_CONTRACTOR", (("schedule", "SI"),), BASE, disputed=True, subject_id="C01"),)
        aggregate = evaluation_aggregates(current, min_sample=5)
        self.assertEqual(aggregate, (("schedule", 6, 4, 4 / 6),))

    def test_card_is_source_linked_and_does_not_create_global_score(self):
        item = evidence()
        card = build_trust_card(tenant_id="T01", subject_type="CONTRACTOR", subject_id="C01", as_of=BASE,
                                evidence=(item,), evaluations=(Evaluation("EV01", "T01", "AS01", "WORKER_TO_CONTRACTOR", (("schedule", "SI"),), BASE, subject_id="C01"),), min_sample=1)
        claim = next(claim for claim in card.claims if claim.code == "EVIDENCE_DOCUMENT_REVIEW")
        self.assertEqual(claim.status, "SUPPORTED")
        self.assertEqual(claim.source_ids, ("SRC01",))
        self.assertNotIn("score", " ".join(claim.code for claim in card.claims).lower())

    def test_card_does_not_cross_tenant_or_subject(self):
        foreign = EvidenceRecord("EV02", "T02", "CONTRACTOR", "C01", "DOCUMENT_REVIEW", "EVIDENCIA_REVISADA",
                                 source(), "FAENA_TERMS", "foreign", BASE, BASE, BASE + timedelta(days=10), "REV02")
        card = build_trust_card(tenant_id="T01", subject_type="CONTRACTOR", subject_id="C01", as_of=BASE,
                                evidence=(foreign,))
        claim = next(claim for claim in card.claims if claim.code == "EVIDENCE_DOCUMENT_REVIEW")
        self.assertEqual((claim.status, claim.evidence_ids), ("UNKNOWN", ()))

    def test_croma_normalization_requires_citation_and_handles_no_results(self):
        query = NormativeQuery("CL", "jornada agricola", BASE)
        response = normalize_croma_response({"status": "OK", "references": [{"id": "N01", "source_id": "SRC01", "title": "Ley Chile", "reference": "1176603", "summary": "texto", "as_of": BASE}]}, query=query, retrieved_at=BASE)
        self.assertEqual((response.status, response.references[0].source.provider), ("OK", "CROMA"))
        missing = normalize_croma_response({"status": "OK", "references": [{"id": "N01"}]}, query=query, retrieved_at=BASE)
        self.assertEqual(missing.status, "SCHEMA_ERROR")
        empty = normalize_croma_response({"status": "NO_RESULTS"}, query=query, retrieved_at=BASE)
        self.assertEqual(empty.status, "NO_RESULTS")


if __name__ == "__main__":
    unittest.main()
