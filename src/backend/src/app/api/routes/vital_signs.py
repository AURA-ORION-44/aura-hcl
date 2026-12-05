from app import state

from typing import Annotated
from pydantic import create_model

from fastapi import APIRouter, Query, status
from fastapi import Depends

from app.deps import TestManagementServiceDep
from app.deps import VitalSignsManagementServiceDep
from app.services.monitored_vital_sign import MonitoredVitalSign

from sqlalchemy.orm import Session
from app.db import get_db

router = APIRouter(prefix="/api", tags=["vital signs"])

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

#permet de rajouter un paramètre (lien?param=...)
query_parameters = {"encounter_id": int}
query_model = create_model("Query", **query_parameters)
@router.post("/rm_mon")
def rm_mon(service: VitalSignsManagementServiceDep, params: query_model = Depends()):
    params_as_dict = params.dict()
    encounter_id = params_as_dict["encounter_id"]
    return service.delete_monitored_vital_sign(encounter_id)
