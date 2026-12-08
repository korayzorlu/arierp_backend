from django.db.models import Q

import json
from compliance.models import ThirdPerson
from django.core.mail import EmailMessage, send_mail
from django.conf import settings

import re
import time
from datetime import datetime,date

from partners.models import Partner
from compliance.models import *

def create_third_person(self,scan_result):
    if self.name is not None and self.name != "" and self.name != "None":
        name = self.name
    else:
        catched_name = re.search(r"-\s*(.*?)\s*-", self.description)
        if catched_name:
            name = catched_name.group(1)
        else:
            name = ""

    if scan_result["status"] == 'cleared':
        status = 'need_document'
    else:
        status = 'pending'
        
    if name and name != "" and status == 'pending':
        send_email_for_third_person(name,self.tc_vkn_no or "",type="finmaks")

    if name and name != "" and status == 'need_document':
        send_email_for_third_person_document(name,self.tc_vkn_no or "",type="finmaks")
    
    #old_obj = ThirdPerson.objects.filter(company = self.company, tc_vkn_no = self.tc_vkn_no, name = name, is_vpos=self.is_vpos).first()
    if self.tc_vkn_no is not None and self.tc_vkn_no != "" and self.tc_vkn_no != "None":
        old_obj = ThirdPerson.objects.filter(tc_vkn_no = self.tc_vkn_no).first()
    else:
        old_obj = None
    if old_obj:
        old_obj.bank_activities.add(self)
        if scan_result["status"] != 'cleared':
            old_obj.status = 'pending'
        # if scan_result["status"] == 'cleared':
        #     old_obj.status = 'cleared'
        old_obj.save()

        return {"is_new": False, "status": old_obj.status}
    else:
        new_obj = ThirdPerson.objects.create(
            company=self.company,
            name=name,
            tc_vkn_no=self.tc_vkn_no,
            status=status,
            results=scan_result["details"] if scan_result["details"] else None,
            #is_vpos = self.is_vpos
        )

        new_obj.bank_activities.add(self)
        new_obj.save()

        return {"is_new": True, "status": new_obj.status}
    
def create_third_person_vpos(self,scan_result):
    if scan_result["status"] == 'cleared':
        status = 'need_document'
    else:
        status = 'pending'

    if self.kart_sahibi_ad_soyad and self.kart_sahibi_ad_soyad != "" and status == 'pending':
        try:
            send_email_for_third_person(self.kart_sahibi_ad_soyad,"",type="vpos")
        except Exception as e:
            print(f"Error sending email for third person: {e}")

    if self.kart_sahibi_ad_soyad and self.kart_sahibi_ad_soyad != "" and status == 'need_document':
        try:
            send_email_for_third_person_document(self.kart_sahibi_ad_soyad,"",type="vpos")
        except Exception as e:
            print(f"Error sending email for third person document: {e}")

    old_obj = None
    if self.ext_transaction_id:
        old_obj = ThirdPerson.objects.filter(vpos_transactions__ext_transaction_id = self.ext_transaction_id).first()

    if old_obj:
        old_obj.vpos_transactions.add(self)
        if scan_result["status"] == 'cleared' and ThirdPersonDocument.objects.filter(third_person=old_obj).exists():
            old_obj.status = 'pending'
        elif scan_result["status"] == 'cleared' and not ThirdPersonDocument.objects.filter(third_person=old_obj).exists():
            old_obj.status = 'need_document'
        elif scan_result["status"] == 'collection_denied':
            old_obj.status = status

        old_obj.save()

        return {"is_new": False, "status": old_obj.status}
    else:

        new_obj = ThirdPerson.objects.create(
            company=self.company,
            name=self.kart_sahibi_ad_soyad,
            status=status,
            results=scan_result["details"] if scan_result["details"] else None,
            #vpos_transaction = self,
            is_vpos = True
        )

        new_obj.vpos_transactions.add(self)
        new_obj.save()

        return {"is_new": True, "status": new_obj.status}

def send_email_for_third_person(name,tc_vkn_no,type):       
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
            
    subject = f'3. ŞAHIS ÖDEMESİ - KONTROL GEREKİYOR{" (SANAL POS)" if type=="vpos" else ""}'
    message = f'''
        Aşağıdaki kişi/kurum için yasaklı liste kontrolü gerekmektedir. Lütfen kontrol ediniz.

        {name} - {tc_vkn_no}

        Arınet 3. Şahıs Kontrol Ekranı: {"https://arinet.arileasing.com.tr/vpos-third-persons" if type=="vpos" else "https://arinet.arileasing.com.tr/third-persons"}

    '''
    from_email = 'Arınet <noreply@arileasing.com.tr>'
    recipient_list = settings.THIRD_PERSON_EMAIL_LIST

    send_outlook_email(subject, message, from_email, recipient_list)

def send_email_for_third_person_document(name,tc_vkn_no,type):       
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
            
    subject = f'3. ŞAHIS ÖDEMESİ - BELGE/KİMLİK GEREKİYOR{" (SANAL POS)" if type=="vpos" else ""}'
    message = f'''
        Aşağıdaki kişi/kurum için belge/kimlik yüklenmesi gerekmektedir. Lütfen kontrol ediniz.

        {name} - {tc_vkn_no}

        Arınet 3. Şahıs Kontrol Ekranı: {"https://arinet.arileasing.com.tr/vpos-third-persons" if type=="vpos" else "https://arinet.arileasing.com.tr/third-persons"}

    '''
    from_email = 'Arınet <noreply@arileasing.com.tr>'
    recipient_list = settings.THIRD_PERSON_DOCUMENT_EMAIL_LIST

    send_outlook_email(subject, message, from_email, recipient_list)

def send_email_for_third_person_cleared(data):       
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
    
    if data.get("type") == "vpos":
        subject = '3. ŞAHIS ÖDEMESİ - BELGE/KİMLİK EKLENDİ (SANAL POS)'
        message = f'''
            Aşağıdaki kişi/kurum için gerekli olan belge/kimlik sisteme eklenmiştir. Lütfen tahsilat işleminizi kontrol ediniz.
                        
            Ödemeyi Yapan: {data.get("name","")}
            Müşteri: {data.get("customer","")}
            Ödeme Tarihi: {data.get("date","")}
            Ödeme Açıklaması: {data.get("description","")}

            Arınet Sanal Pos Hareketleri Ekranı: https://arinet.arileasing.com.tr/vpos-transactions
        '''
    else:
        subject = '3. ŞAHIS ÖDEMESİ - BELGE/KİMLİK EKLENDİ'
        message = f'''
            Aşağıdaki kişi/kurum için gerekli olan belge/kimlik sisteme eklenmiştir. Lütfen tahsilat işleminizi kontrol ediniz.

            İsim: {data.get("name","")}
            TC/VKN/Pasaport No: {data.get("tc_vkn_no","")}

            Arınet Tahsilat İşleme Ekranı: https://arinet.arileasing.com.tr/collections
        '''

    from_email = 'Arınet <noreply@arileasing.com.tr>'
    recipient_list = settings.THIRD_PERSON_CLEARED_EMAIL_LIST

    send_outlook_email(subject, message, from_email, recipient_list)

def send_email_for_third_person_to_cleared(data):       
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
            
    subject = '3. ŞAHIS ÖDEMESİ - TAMAMLANDI'

    if data.get("type") == "vpos":
        message = f'''
            Aşağıdaki kişi/kurum için gerekli olan sorgu tamamlanmıştır. Lütfen tahsilat işleminizi kontrol ediniz.
            
            Ödemeyi Yapan: {data.get("name","")}
            Müşteri: {data.get("customer","")}
            Ödeme Tarihi: {data.get("date","")}
            Ödeme Açıklaması: {data.get("description","")}

            Arınet Sanal Pos Hareketleri Ekranı: https://arinet.arileasing.com.tr/vpos-transactions
        '''
    else:
        message = f'''
            Aşağıdaki kişi/kurum için gerekli olan sorgu tamamlanmıştır. Lütfen tahsilat işleminizi kontrol ediniz.

            İsim: {data.get("name","")}
            TC/VKN/Pasaport No: {data.get("tc_vkn_no","")}

            Arınet Tahsilat İşleme Ekranı: https://arinet.arileasing.com.tr/collections

        '''
    from_email = 'Arınet <noreply@arileasing.com.tr>'
    recipient_list = settings.THIRD_PERSON_CLEARED_EMAIL_LIST

    send_outlook_email(subject, message, from_email, recipient_list)

def check_third_person_in_partners(company):
    objs = ThirdPerson.objects.select_related().filter(
        (
            Q(status = 'pending') |
            Q(status = 'need_document')
        ) &
        Q(is_vpos = False)
    )
    for obj in objs:
        email_payload = {
            "type": "finmaks",
            "name": obj.name,
            "tc_vkn_no": obj.tc_vkn_no
        }
        
        check_partners = Partner.objects.select_related().filter(
            (
                Q(tc_vkn_no=obj.tc_vkn_no) |
                Q(vat_no=obj.tc_vkn_no)
            ) &
            ~Q(tc_vkn_no__startswith='9999')
        )
        if check_partners.exists() and obj.tc_vkn_no and obj.tc_vkn_no != "":
            obj.status = 'cleared'
            obj.save()
            bank_activities = obj.bank_activities.select_related().all()
            for bank_activity in bank_activities:
                bank_activity.is_reliable_person = True
                bank_activity.third_person_status = 'cleared'
                bank_activity.save()
            # bank_activities.update(
            #     is_reliable_person = True,
            #     third_person_status = 'cleared'
            # )
            send_email_for_third_person_to_cleared(email_payload)

        time.sleep(3)   


def fix_third_person_bank_activity_date(company):
    from leasing.models import BankActivity
    objs=BankActivity.objects.filter(third_person_status__in=['need_document','pending'],bank_activities_third_persons__isnull=False)

    new_date = date.today()
    for obj in objs:
        current_date=obj.created_date
        updated_date=datetime.combine(new_date,current_date.time())
        obj.created_date=updated_date
        obj.save()