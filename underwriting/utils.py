import ast
import json
from django.conf import settings

import requests
from requests.auth import HTTPBasicAuth
import re

from common.utils.common_utils import catch_name_from_description
from compliance.models import BlackListPerson

def check_third_person_status(self):
    if self.name is not None and self.name != "" and self.name != "None":
        name = self.name
    else:
        name = catch_name_from_description(self)

    if name and name != "":
        # Aranacak isim ve isteğe bağlı parametreler
        params = {
            "name": str(name),     # en az 3 karakter
            "searchType": 1,            # 0: Any, 1: Individual (varsayılan)
            "start": 0,                 # sayfalama başlangıcı
            "limit": 20,                # maksimum 50
            #"birthYear": "1980",
            "minMatchRate": 100,
            "isDeepSearch": True
        }

        response = requests.get(
            f"{settings.SANCTION_SCANNER_URL}/api/Search/SearchByName",
            params=params,
            auth=HTTPBasicAuth(settings.SANCTION_SCANNER_USERNAME, settings.SANCTION_SCANNER_PASSWORD)
        ).json()

        #print(response["Result"])

        
        try:
            if len(response["Result"]["Result"]) == 0:
                return {"status": "cleared", "details": None}
            else:
                return {"status": "matched", "details": ast.literal_eval(str(response["Result"]["Result"]).replace("'", "\x00").replace('"', "'").replace("\x00", '"'))}
        except:
            if BlackListPerson.objects.filter(name=name).exists():
                response_data = [
                    {
                        "Type": "Watchlist",
                        "ssid": "",
                        "Basis": None,
                        "Email": None,
                        "Links": [],
                        "Title": None,
                        "Gender": None,
                        "Images": [],
                        "Origin": None,
                        "Remark": None,
                        "Country": None,
                        "Summary": None,
                        "FullName": name,
                        "Function": "Yasaklı Listesinde Var",
                        "Language": None,
                        "LastName": "",
                        "LastSeen": None,
                        "ListedOn": "",
                        "PepClass": None,
                        "Position": None,
                        "BirthDate": None,
                        "DeathDate": None,
                        "DeathYear": None,
                        "Documents": [],
                        "FirstName": "",
                        "FirstSeen": None,
                        "MatchRate": 100,
                        "MediaData": [],
                        "ProfileId": "",
                        "Committees": None,
                        "DataSource": None,
                        "EntityType": "",
                        "FatherName": None,
                        "IsMatchAka": False,
                        "MiddleName": None,
                        "OtherNames": [
                            {
                                "Quality": None,
                                "FullName": name,
                                "Language": None,
                                "NameType": "Full Name",
                                "OtherInformation": None
                            }
                        ],
                        "PepClassId": None,
                        "ProfileKey": "15459358659065259668",
                        "ProgramKey": None,
                        "VesselFlag": None,
                        "VesselType": None,
                        "CountryCode": None,
                        "Designation": None,
                        "MatchedName": name,
                        "Nationality": None,
                        "ProgramName": "",
                        "SanctionSet": None,
                        "SubmittedBy": None,
                        "VesselOwner": None,
                        "BirthDetails": [],
                        "BlacklistName": "Yasaklı Listesinde Var",
                        "CitizenDetail": None,
                        "HonoricPrefix": None,
                        "HonoricSuffix": None,
                        "Justification": None,
                        "Modifications": [],
                        "VesselTonnage": None,
                        "AddressDetails": [],
                        "ContactDetails": None,
                        "IsAutoResolved": False,
                        "LastUpdateDate": None,
                        "MemberShipData": [],
                        "VesselCallSign": None,
                        "BlackListTypeId": None,
                        "MatchedNameType": "Name",
                        "LinkedCorporates": [],
                        "OtherInformation": "",
                        "RegisteredNumber": None,
                        "BlacklistFlagCode": "",
                        "LinkedIndividuals": [],
                        "ListingInformation": None,
                        "RecordUniqueNumber": None,
                        "IsSecondarySanction": False,
                        "VesselGrossRegisteredTonnage": None
                    }
                ]
                return {"status": "matched", "details": response_data}
            else:
                return {"status": "cleared", "details": None}
    else:
        return {"status": "matched", "details": None}
    
def check_third_person_status_vpos(name):
    if name and name != "":
        # Aranacak isim ve isteğe bağlı parametreler
        params = {
            "name": str(name),     # en az 3 karakter
            "searchType": 1,            # 0: Any, 1: Individual (varsayılan)
            "start": 0,                 # sayfalama başlangıcı
            "limit": 20,                # maksimum 50
            #"birthYear": "1980",
            "minMatchRate": 100,
            "isDeepSearch": True
        }

        response = requests.get(
            f"{settings.SANCTION_SCANNER_URL}/api/Search/SearchByName",
            params=params,
            auth=HTTPBasicAuth(settings.SANCTION_SCANNER_USERNAME, settings.SANCTION_SCANNER_PASSWORD)
        ).json()

        #print(response["Result"])

        try:
            if len(response["Result"]["Result"]) == 0:
                return {"status": "cleared", "details": None}
            else:
                return {"status": "matched", "details": ast.literal_eval(str(response["Result"]["Result"]).replace("'", "\x00").replace('"', "'").replace("\x00", '"'))}
        except:
            if BlackListPerson.objects.filter(name=name).exists():
                response_data = [
                    {
                        "Type": "Watchlist",
                        "ssid": "",
                        "Basis": None,
                        "Email": None,
                        "Links": [],
                        "Title": None,
                        "Gender": None,
                        "Images": [],
                        "Origin": None,
                        "Remark": None,
                        "Country": None,
                        "Summary": None,
                        "FullName": name,
                        "Function": "Yasaklı Listesinde Var",
                        "Language": None,
                        "LastName": "",
                        "LastSeen": None,
                        "ListedOn": "",
                        "PepClass": None,
                        "Position": None,
                        "BirthDate": None,
                        "DeathDate": None,
                        "DeathYear": None,
                        "Documents": [],
                        "FirstName": "",
                        "FirstSeen": None,
                        "MatchRate": 100,
                        "MediaData": [],
                        "ProfileId": "",
                        "Committees": None,
                        "DataSource": None,
                        "EntityType": "",
                        "FatherName": None,
                        "IsMatchAka": False,
                        "MiddleName": None,
                        "OtherNames": [
                            {
                                "Quality": None,
                                "FullName": name,
                                "Language": None,
                                "NameType": "Full Name",
                                "OtherInformation": None
                            }
                        ],
                        "PepClassId": None,
                        "ProfileKey": "15459358659065259668",
                        "ProgramKey": None,
                        "VesselFlag": None,
                        "VesselType": None,
                        "CountryCode": None,
                        "Designation": None,
                        "MatchedName": name,
                        "Nationality": None,
                        "ProgramName": "",
                        "SanctionSet": None,
                        "SubmittedBy": None,
                        "VesselOwner": None,
                        "BirthDetails": [],
                        "BlacklistName": "Yasaklı Listesinde Var",
                        "CitizenDetail": None,
                        "HonoricPrefix": None,
                        "HonoricSuffix": None,
                        "Justification": None,
                        "Modifications": [],
                        "VesselTonnage": None,
                        "AddressDetails": [],
                        "ContactDetails": None,
                        "IsAutoResolved": False,
                        "LastUpdateDate": None,
                        "MemberShipData": [],
                        "VesselCallSign": None,
                        "BlackListTypeId": None,
                        "MatchedNameType": "Name",
                        "LinkedCorporates": [],
                        "OtherInformation": "",
                        "RegisteredNumber": None,
                        "BlacklistFlagCode": "",
                        "LinkedIndividuals": [],
                        "ListingInformation": None,
                        "RecordUniqueNumber": None,
                        "IsSecondarySanction": False,
                        "VesselGrossRegisteredTonnage": None
                    }
                ]
                return {"status": "matched", "details": response_data}
            else:
                return {"status": "cleared", "details": None}
    else:
        return {"status": "matched", "details": None}