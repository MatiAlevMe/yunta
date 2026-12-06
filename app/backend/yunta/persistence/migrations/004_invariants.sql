-- 004 — invariantes SQL obligatorias I1–I8 (INTEGRACION_BACKEND §5).
-- La validación de servicio también aplica; estas defensas no se pueden eludir con SQL directo.
-- Intervalos semiabiertos [start_at, end_at): s1 < e2 AND s2 < e1.

-- I1 · Los compromisos de una faena no superan su capacidad.
CREATE TRIGGER trg_assignments_capacity_ins
BEFORE INSERT ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
BEGIN
    SELECT RAISE(ABORT, 'I1: capacidad de faena excedida')
    WHERE (SELECT COUNT(*) FROM assignments a
           WHERE a.faena_id = NEW.faena_id
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT capacity FROM faenas WHERE id = NEW.faena_id);
END;

CREATE TRIGGER trg_assignments_capacity_upd
BEFORE UPDATE OF state ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
BEGIN
    SELECT RAISE(ABORT, 'I1: capacidad de faena excedida')
    WHERE (SELECT COUNT(*) FROM assignments a
           WHERE a.faena_id = NEW.faena_id
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT capacity FROM faenas WHERE id = NEW.faena_id);
END;

-- I2 · Un trabajador no puede tener dos compromisos superpuestos.
CREATE TRIGGER trg_assignments_overlap_ins
BEFORE INSERT ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
BEGIN
    SELECT RAISE(ABORT, 'I2: compromiso superpuesto del trabajador')
    WHERE EXISTS (
        SELECT 1
        FROM assignments a
        JOIN faenas f1 ON f1.id = NEW.faena_id
        JOIN faenas f2 ON f2.id = a.faena_id
        WHERE a.worker_id = NEW.worker_id
          AND a.id <> NEW.id
          AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
          AND f1.start_at < f2.end_at
          AND f2.start_at < f1.end_at
    );
END;

CREATE TRIGGER trg_assignments_overlap_upd
BEFORE UPDATE OF state ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
BEGIN
    SELECT RAISE(ABORT, 'I2: compromiso superpuesto del trabajador')
    WHERE EXISTS (
        SELECT 1
        FROM assignments a
        JOIN faenas f1 ON f1.id = NEW.faena_id
        JOIN faenas f2 ON f2.id = a.faena_id
        WHERE a.worker_id = NEW.worker_id
          AND a.id <> NEW.id
          AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
          AND f1.start_at < f2.end_at
          AND f2.start_at < f1.end_at
    );
END;

-- I3 · Confirmar exige oferta ACCEPTED y recibo de la misma persona, faena y versión.
CREATE TRIGGER trg_assignments_no_direct_confirm
BEFORE INSERT ON assignments
WHEN NEW.state = 'CONFIRMADA'
BEGIN
    SELECT RAISE(ABORT, 'I3: confirmar exige transición con oferta aceptada y recibo');
END;

CREATE TRIGGER trg_assignments_confirm_requires_receipt
BEFORE UPDATE OF state ON assignments
WHEN NEW.state = 'CONFIRMADA' AND OLD.state <> 'CONFIRMADA'
BEGIN
    SELECT RAISE(ABORT, 'I3: confirmación sin oferta aceptada y recibo')
    WHERE NEW.acceptance_receipt_id IS NULL
       OR NOT EXISTS (
            SELECT 1
            FROM acceptance_receipts r
            JOIN offers o ON o.id = r.offer_id
            JOIN faenas f ON f.id = NEW.faena_id
            WHERE r.id = NEW.acceptance_receipt_id
              AND r.assignment_id = NEW.id
              AND r.worker_id = NEW.worker_id
              AND r.tenant_id = NEW.tenant_id
              AND o.assignment_id = NEW.id
              AND o.state = 'ACCEPTED'
              AND o.terms_version = r.terms_version
              AND o.terms_version = f.terms_version
       );
END;

-- I5 · No reducir capacidad bajo la ocupación ni cambiar condiciones con compromisos.
CREATE TRIGGER trg_faenas_capacity_guard
BEFORE UPDATE OF capacity ON faenas
WHEN NEW.capacity < (
    SELECT COUNT(*) FROM assignments a
    WHERE a.faena_id = NEW.id
      AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
)
BEGIN
    SELECT RAISE(ABORT, 'I5: capacidad menor que la ocupación comprometida');
END;

CREATE TRIGGER trg_faenas_material_change_guard
BEFORE UPDATE OF terms_version, status ON faenas
WHEN EXISTS (
    SELECT 1 FROM assignments a
    WHERE a.faena_id = NEW.id
      AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
)
AND (
    NEW.terms_version <> OLD.terms_version
    OR (NEW.status = 'CANCELLED' AND OLD.status <> 'CANCELLED')
)
BEGIN
    SELECT RAISE(ABORT, 'I5: cambio material con compromisos activos');
END;

-- I8 · Asientos por opción y capacidad del recurso compartido por tramo.
CREATE TRIGGER trg_assignments_transport_ins
BEFORE INSERT ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
AND NEW.transport_option_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'I8: asientos del transporte excedidos')
    WHERE (SELECT COUNT(*) FROM assignments a
           WHERE a.transport_option_id = NEW.transport_option_id
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT seats FROM transport_options WHERE id = NEW.transport_option_id);

    SELECT RAISE(ABORT, 'I8: capacidad del recurso compartido excedida')
    WHERE (SELECT COUNT(*) FROM assignments a
           JOIN transport_options ta ON ta.id = a.transport_option_id
           JOIN transport_options tn ON tn.id = NEW.transport_option_id
           WHERE ta.resource_id IS NOT NULL
             AND ta.resource_id = tn.resource_id
             AND ta.departure_at = tn.departure_at
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT r.capacity
              FROM transport_resources r
              JOIN transport_options tn ON tn.resource_id = r.id
              WHERE tn.id = NEW.transport_option_id);
END;

CREATE TRIGGER trg_assignments_transport_upd
BEFORE UPDATE OF state, transport_option_id ON assignments
WHEN NEW.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
AND NEW.transport_option_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'I8: asientos del transporte excedidos')
    WHERE (SELECT COUNT(*) FROM assignments a
           WHERE a.transport_option_id = NEW.transport_option_id
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT seats FROM transport_options WHERE id = NEW.transport_option_id);

    SELECT RAISE(ABORT, 'I8: capacidad del recurso compartido excedida')
    WHERE (SELECT COUNT(*) FROM assignments a
           JOIN transport_options ta ON ta.id = a.transport_option_id
           JOIN transport_options tn ON tn.id = NEW.transport_option_id
           WHERE ta.resource_id IS NOT NULL
             AND ta.resource_id = tn.resource_id
             AND ta.departure_at = tn.departure_at
             AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
             AND a.id <> NEW.id)
          >= (SELECT r.capacity
              FROM transport_resources r
              JOIN transport_options tn ON tn.resource_id = r.id
              WHERE tn.id = NEW.transport_option_id);
END;
