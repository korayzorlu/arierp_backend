from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from contracts.models import *
from finance.models import *
from finance.utils.vpos_utils import fetch_smartis_token,fetch_vpos_smartis,pretty
from common.utils.common_utils import lease_flex_request_to_list

import pandas as pd
import json
import os
import pyodbc
import requests

class Command(BaseCommand):
    help = 'Exports parts to JSON file'
    
    def get_or_none(classmodel, **kwargs):
        try:
            return classmodel.objects.get(**kwargs)
        except classmodel.DoesNotExist:
            return None

    def add_arguments(self, parser):
        parser.add_argument('-c', type=str, help='Company to associate with operation')

    def handle(self, *args, **options):
        company = options.get('c')

        print("processing...")

        url = "https://sanalpos.halkbank.com.tr/servlet/cc5ApiServer"
            
        payload = {
            "Name": settings.SANALPOS_NAME,
            "Password": settings.SANALPOS_PASSWORD,
            "ClientId": settings.SANALPOS_CLIENT_ID,
        }

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
            <CC5Request>
                <Name>{settings.SANALPOS_NAME}</Name>
                <Password>{settings.SANALPOS_PASSWORD}</Password>
                <ClientId>{settings.SANALPOS_CLIENT_ID}</ClientId>
                <OrderId>61863268437786897404</OrderId>
                <Extra>
                    <ORDERSTATUS>QUERY</ORDERSTATUS>
                </Extra>
            </CC5Request>
        """


        response = requests.post(url, data={"DATA": xml})
        print(response.status_code)
        print(response.text)


        print("done!")