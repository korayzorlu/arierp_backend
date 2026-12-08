from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from contracts.models import *
from finance.models import *
from finance.tasks import fetch_partner_advances

import pandas as pd
import json
import os
import pyodbc

from zeep import Client
from zeep.transports import Transport
import requests

class Command(BaseCommand):
    help = 'Exports parts to JSON file'
    
    def get_or_none(classmodel, **kwargs):
        try:
            return classmodel.objects.get(**kwargs)
        except classmodel.DoesNotExist:
            return None

    def handle(self, *args, **options):
        print("processing...")

        url = "http://localhost:8000/api/finance/add_vpos_transaction_test/"

        payload = {
            "Ad": "AYANA TURİZM SEYAHAT DANIŞMANLIK SANAYİ VE TİCARET",
            "Fax": "",
            "Ilce": "MERAM",
            "Ulke": "TÜRKİYE",
            "Adres": "yorgancı mah hamamlı sok no: 2a iç kapı no: 1",
            "EMail": "mehmethan42@hotmail.com",
            "Posta": "42",
            "Sehir": "KONYA",
            "SoyAd": "LİMİTEDŞİRKET",
            "Uyruk": "",
            "Telefon": "5322882606",
            "VergiNo": "1080741026",
            "BankCode": "B000471",
            "Cinsiyet": "",
            "FirmaAdi": "AYANA TURİZM SEYAHAT DANIŞMANLIK SANAYİ VE TİCARET LİMİTEDŞİRKETİ",
            "IkinciAd": "",
            "Password": "1234",
            "UserName": "VisualPos",
            "CompanyId": "8ca8cc74-02d6-417e-bd4c-6568286187a3",
            "KurumTipi": "1",
            "WebSitesi": "",
            "DogumTarih": "1980-1-1",
            "Ilce_Birey": "MERAM",
            #"PaidAmount": 9743.12,
            "PaidAmount": 343.98,
            "PasaportNo": "",
            "TCKimlikNo": "1080741026",
            "Ulke_Birey": "TÜRKİYE",
            "Adres_Birey": "yorgancı mah hamamlı sok no: 2a iç kapı no: 1",
            "KartAdSoyad": "FARUK AKGEZEN",
            "TaksitNo": 1,
            "MusteriTipi": 1,
            "Posta_Birey": "42",
            "ProcessDate": "2026-11-17T11:19:16.9252491+03:00",
            "Sehir_Birey": "KONYA",
            "ContractCode": "70725.1.0",
            "CurrencyCode": "TL",
            "IletisimList": [
                {
                    "IletisimTuru": "5",
                    "IletisimDegeri": "0 532 288 26 06"
                }
            ],
            "VergiDairesi": "MEVLANA",
            "ValidationKey": "789ABC_xY2pQ9kL5mN8oR3sT6uV1wX4zE7fG",
            "VergiNo_Birey": "1080741026",
            "ExtTransactionId": "8798798495498",
            "IletisimList_Birey": [
                {
                    "IletisimTuru": "5",
                    "IletisimDegeri": "0 532 288 26 06"
                }
            ],
            "VergiDairesi_Birey": "MEVLANA",
            "LeasePostingGroupId": False
        }
        
        response = requests.post(url, json=payload)
        print(response.status_code, response.json())

        print("done!")