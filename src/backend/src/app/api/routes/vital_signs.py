from app import state

from typing import Annotated
from pydantic import create_model

from fastapi import APIRouter, Query, status
from fastapi import Depends

from app.deps import TestManagementServiceDep
from app.deps import VitalSignsManagementServiceDep
from app.deps import HospitalizationManagementServiceDep
from app.utils.vital_signs.monitored_vital_sign import MonitoredVitalSign

from sqlalchemy.orm import Session
from app.db import get_db

router = APIRouter(prefix="/api/vital_signs", tags=["vital signs"])

@router.post("/create_captured_vital_sign")
def create_captured_vital_sign(service: VitalSignsManagementServiceDep):
    service.create_captured_vital_sign()
    return "created"

@router.get("/get_mon_list")
def get_mon_list():
    return state.monitored_vital_sign_list

query_parameters = {"encounter_id": int}
query_model = create_model("Query", **query_parameters)
@router.post("/add_mon")
def add_mon(service: VitalSignsManagementServiceDep, params: query_model = Depends()):
    params_as_dict = params.dict()
    encounter_id = params_as_dict["encounter_id"]
    return service.create_monitored_vital_sign(encounter_id)

#pas sur que ce soit intéressant
@router.get("/buffers")
def get_all_buffers():
    L = []
    for m in state.monitored_vital_sign_list:
        L.append(m.get_buffers())
    return L

@router.get("/monitored_vital_signs")
def get_all_monitoredvitalsigns(hospitalizationService: HospitalizationManagementServiceDep, monitoringService: VitalSignsManagementServiceDep, limit:int):
    monitored_vital_sign_list = []
    encounter_ids = []
    # get the list of current hospitalization to be able to get the encounter ids
    currentHospitalizations = hospitalizationService.get_list_current_hospitalizations(limit)
    # get the monitored_vital_signs for each encounters
    for hospitalization in currentHospitalizations:
        encounter_id = hospitalization.encounter_id
        m = monitoringService.get_monitored_vital_sign(encounter_id)
        if m == None:
            monitoringService.create_monitored_vital_sign(encounter_id)
            m = monitoringService.get_monitored_vital_sign(encounter_id)
        monitored_vital_sign_list.append(m.buffers)
        encounter_ids.append(encounter_id)
    print("------------------------", monitored_vital_sign_list[0]['ecg'].values, '-------------------------')
    return [monitored_vital_sign_list, encounter_ids]


#permet de rajouter un paramètre (lien?param=...)
query_parameters = {"encounter_id": int}
query_model = create_model("Query", **query_parameters)
@router.post("/rm_mon")
def rm_mon(service: VitalSignsManagementServiceDep, params: query_model = Depends()):
    params_as_dict = params.dict()
    encounter_id = params_as_dict["encounter_id"]
    return service.delete_monitored_vital_sign(encounter_id)
