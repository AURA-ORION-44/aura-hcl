from app import state

from datetime import datetime

from app.errors import Conflict, NotFound
from app.models.patient import Patient
from app.models.pathology import ALLERGY_TYPE_CODE, Pathology
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dao.vital_signs import VitalSignsDAO
from app.models.vitalSigns import VitalSigns
from app.utils.vital_signs.monitored_vital_sign import MonitoredVitalSign

from app.dao.captured_vital_sign import CapturedVitalSignDAO
from app.models.capturedVitalSign import CapturedVitalSign


class VitalSignsManagementService:
    def __init__(self, session: Session):
        self.session = session
        self.vital_signs = VitalSignsDAO(self.session)
        self.captured_vital_sign = CapturedVitalSignDAO(self.session)

    def create_vital_signs(self, weightKg: int, heightCm: int, encounterId) -> None:
        vs = VitalSigns(weightKg, heightCm, encounterId)
        self.vital_signs.create(vs)
        self.session.commit()

    def create_captured_vital_sign(self) -> None:
        cvs = CapturedVitalSign(1, "vital test", 500, [(datetime.now(), 1), (datetime.now(), 2)], False)
        self.captured_vital_sign.create(cvs)
        self.session.commit()

    def get_captured_vital_sign(self, id) -> CapturedVitalSign:
        return self.captured_vital_sign.get(id)

    def list_captured_vital_sign(self, encounter_id: int) -> list[CapturedVitalSign]:
        return self.captured_vital_sign.list_all(encounter_id, limit)

    def get_monitored_vital_sign(self, encounter_id) -> MonitoredVitalSign | None:
        for m in state.monitored_vital_sign_list:
            if m.encounter_id == encounter_id:
                return m
        return None

    def create_monitored_vital_sign(self, encounter_id) -> bool:
        m = MonitoredVitalSign(encounter_id)
        m.run(verbose=True)
        state.monitored_vital_sign_list.append(m)
        return True

    def delete_monitored_vital_sign(self, encounter_id) -> bool:
        for m in state.monitored_vital_sign_list:
            if m.get_encounter_id() == encounter_id:
                state.monitored_vital_sign_list.remove(m)
                return True
        return False
