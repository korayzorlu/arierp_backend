from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.core.mail import EmailMessage, send_mail

from contracts.models import *
from leasing.models import *
from leasing.tasks import set_delivery_task

import pandas as pd
import json
import os
import pyodbc

class Command(BaseCommand):
    help = 'Exports parts to JSON file'
    
    def get_or_none(classmodel, **kwargs):
        try:
            return classmodel.objects.get(**kwargs)
        except classmodel.DoesNotExist:
            return None

    def add_arguments(self, parser):
        parser.add_argument('-c', type=str, help='Company to associate with operation')
        parser.add_argument('-e', type=str, default='koray.zorlu@arileasing.com.tr', help='Company to associate with operation')

    def handle(self, *args, **options):
        company = options.get('c')
        email = options.get('e')

        print("processing...")

        data = ["17356", "19176", "27817/2", "31100", "35324", "38729/8", "48233/1", "52288", "56223", "56224", "57502/3", "57631", "58123", "61226/3", "61666", "63727", "66389", "66390", "69333", "70555", "71061/1", "71196", "71763", "71836/1", "71926/1", "72210/1", "72297", "72358", "72438", "72443", "72445", "72451", "72452", "72453", "72454", "72455", "72456", "72457", "72458", "72459", "72460", "72461", "72503", "72504", "72505", "72506", "72507", "72509", "72525", "72526", "72527", "72528", "72529", "72531", "72533", "72534", "72535", "72536", "72537", "72546", "72547", "72548", "72549", "72555", "72556", "72558", "72559", "72560", "72561", "72625", "72626", "72627", "72633", "72635", "72636", "72642", "72643", "72644", "72645", "72652", "72653", "72661", "72662", "72663", "72667", "72676", "72677", "72679", "72732", "72735", "72736", "72744", "72758"]        
        
        objs = Lease.objects.filter(contract__code__in=data,is_last_project=True).order_by('code','-id').distinct('code')

        all_leases = Lease.objects.filter()
        main_lease_ids = [obj.main_lease_id for obj in all_leases if obj.main_lease_id]
        all_old_leases = Lease.objects.filter(
            main_lease_id__in=main_lease_ids
        ).annotate(
            lease_id_int=Cast('lease_id', IntegerField())
        ).only('uuid', 'code', 'main_lease_id').order_by('-lease_id_int')
        
        old_leases_map = {}
        for lease in all_old_leases:
            old_leases_map.setdefault(lease.main_lease_id, []).append(lease)
        

        data = {
            "Sözleşme": [],
            "Kira Planı": [],
            "Eski Versiyon": [],
            "Statü": [],
            "Müşteri": [],
            "Müşteri TC/VKN": [],
            "PB": [],
            "Sözleşme Tarihi": [],
            "Vade Sonu Tarihi": [],
        }

        for obj in objs:
            print(f"kp: {obj.code} - statü: {obj.lease_status}")

            if obj.contract.partner.tc_vkn_no and obj.contract.partner.tc_vkn_no != "" and obj.contract.partner.tc_vkn_no != "None":
                tc_vkn_no = obj.contract.partner.tc_vkn_no
            else:
                tc_vkn_no = obj.contract.partner.vat_no

            last_installment = Installment.objects.filter(lease=obj,type='5').first()

            old_leases = sorted(
                old_leases_map.get(obj.main_lease_id, []),
                key=lambda l: l.main_lease_id,
                reverse=True
            )
    
            old_lease = None
    
            for ol in old_leases:
                if obj.contract != ol.contract and int(obj.lease_id) > int(ol.lease_id):
                    old_lease = ol
                    break

            data["Sözleşme"].append(obj.contract.code)
            data["Kira Planı"].append(obj.code)
            data["Müşteri"].append(obj.contract.partner.name if obj.contract.partner else "")
            data["Müşteri TC/VKN"].append(tc_vkn_no)
            data["PB"].append(obj.currency.code if obj.currency else "")
            data["Sözleşme Tarihi"].append(obj.signature_date.strftime("%d.%m.%Y") if obj.signature_date else "")
            data["Vade Sonu Tarihi"].append(last_installment.payment_date.strftime("%d.%m.%Y") if last_installment and last_installment.payment_date else "")
            data["Statü"].append(obj.get_lease_status_display())
            data["Eski Versiyon"].append(old_lease.code if old_lease else "")

        df = pd.DataFrame(data)
        df = df.drop_duplicates()
        if "Statü Değişme Tarihi" in df.columns:
            df["Statü Değişme Tarihi"] = pd.to_datetime(df["Statü Değişme Tarihi"]).dt.tz_localize(None)
    
        numeric_columns = [
    
        ]
    
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        
        base_path = os.path.join(os.getcwd(), "media", "docs", "8ca8cc74-02d6-417e-bd4c-6568286187a3", "leasing", "active_leases", "documents")
        if not os.path.exists(base_path):
                os.makedirs(base_path)

        excel_dosyasi_adi = f"{base_path}/{datetime.today().strftime('%d-%m-%Y')}-liste.xlsx"
        with pd.ExcelWriter(excel_dosyasi_adi, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Sayfa', index=False)
    
                # Workbook'u al
                workbook = writer.book
                worksheet = writer.sheets['Sayfa']
    
                # Kolon isimlerine göre format uygula
                for idx, col in enumerate(df.columns, 1):  # enumerate 1'den başlıyor
                    if col in numeric_columns:
                        for cell in worksheet.iter_cols(min_col=idx, max_col=idx, min_row=2):
                            for c in cell:
                                c.number_format = '#,##0.00'   # İstediğin format

        with open(excel_dosyasi_adi, "rb") as f:
            excel_content = f.read()

        def send_outlook_email(subject, message, from_email, recipient_list, attachments=None):
            email = EmailMessage(
                subject,
                message,
                from_email,
                recipient_list,
            )
            if attachments:
                for attachment in attachments:
                    email.attach(attachment['name'], attachment['content'], attachment['mimetype'])
            email.send(fail_silently=False)
            #send_mail(subject, message, from_email, recipient_list, fail_silently=False)
                
        subject = 'LİSTE'
        message = f'''
            
    
        '''
        attachments = [
            {
                "name": os.path.basename(excel_dosyasi_adi),   # örn: 14-12-2026-liste.xlsx
                "content": excel_content,
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        ]
        from_email = 'Arınet <noreply@arileasing.com.tr>'
        recipient_list = [email]
    
        send_outlook_email(subject, message, from_email, recipient_list, attachments=attachments)
        
        print("done!")