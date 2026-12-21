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

        params={
            "take": 999999,
            "page": 1,
            "startDate": "2026-12-01",
            "endDate": "2026-12-16",
            "approved": 1,
            # "status": 0,
        }
        
        data = fetch_vpos_smartis(params)

        if data:
            print(len(data))
            for item in data:
                print(pretty(item))
                break
                print(item['KartAdSoyad'])
                print("/")
                leaseflex_requests = lease_flex_request_to_list(item['LeaseFlexRequest'])
                for leaseflex_request in leaseflex_requests:
                    leaseflex_request['KartAdSoyad'] = item['KartAdSoyad']
                    leaseflex_request['TaksitNo'] = item['TaksitNo']
                    print(leaseflex_request)
                    print("------")
                break

        print("done!")