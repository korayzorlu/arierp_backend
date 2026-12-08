from celery import shared_task
from core.celery import app
from django.http import JsonResponse
from django.utils.timezone import make_aware
from django.conf import settings
from django.utils.dateparse import parse_datetime
from django.utils.timezone import now,localtime

import pandas as pd
import io
import pyodbc
import os
import traceback
import logging
from datetime import datetime, date

from .models import *
from users.models import User
from contracts.models import *
from common.models import Currency
from common.utils.common_utils import normalize,safe_decimal
from .utils.finmaks_utils import fetch_finekra_currencies,fetch_finekra_banks,post_finekra_bank_accounts,fetch_finekra_bank_accounts,delete_finekra_bank_account,put_finekra_bank_accounts,get_finmaks_bank_accounts,get_finmaks_transactions
from .utils.vpos_utils import send_vpos_transation_to_leaseflex_test,send_vpos_transation_to_leaseflex
from django.db.models import Q
from leasing.models import BankActivity
from compliance.models import ThirdPerson

@shared_task()
def fetch_partner_advances(company):
    SERVER = "192.168.82.31,1433"
    DATABASE = "ARI_LEASING"
    USERNAME = "lflex"
    PASSWORD = "S!gma2014"

    connectionString = f'''
        DRIVER={{ODBC Driver 18 for SQL Server}};
        SERVER={SERVER};
        DATABASE={DATABASE};
        UID={USERNAME};
        PWD={PASSWORD};
        Provider=SQLNCLI11;
        Integrated Security=SSPI;
        Persist Security Info=False;
        Initial Catalog=MASTER;
        TrustServerCertificate=yes;
    '''

    try:
        conn = pyodbc.connect(connectionString)
        
        SQL_PATH = os.path.join(settings.BASE_DIR, "finance","sql","musteri_avanslari.sql")
        with open(SQL_PATH, "r", encoding="utf-8") as file:
            SQL_QUERY = file.read()

        cursor = conn.cursor()
        cursor.execute(SQL_QUERY)
        
        records = cursor.fetchall()

        external_data=[
            {
                "TrnAccountCrmId" : r.TrnAccountCrmId,
                "TrnAmountLocal" : r.TrnAmountLocal,
            }
            for r in records
        ]

        partners = Partner.objects.select_related().all()
        partners.update(advance_amount=0)
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        partner_by_code = {p.crm_code: p for p in partners if p.crm_code}
        
        previous_progress = 0
        old_obj_count = 0
        new_obj_count = 0
        for index,data in enumerate(external_data):
            current_progress = ((index + 1)/len(external_data))*100

            if current_progress - previous_progress >= 1:
                previous_progress = current_progress
                print(f"{int(current_progress)} %")

            if str(data["TrnAccountCrmId"]):
                obj = (partner_by_code.get(str(data["TrnAccountCrmId"])))
            else:
                obj = None

            if obj:
                old_obj_count += 1
                obj.advance_amount = safe_decimal(data["TrnAmountLocal"])
                obj.save()

                print(obj.advance_amount)

        print(f"{old_obj_count} objects updated and {new_obj_count} objects created for contracts.")

    except Exception as e:
        traceback.print_exc()

@shared_task()
def fetch_finmaks_bank_accounts(company):
    logger = logging.getLogger("django")
    try:
        response = get_finmaks_bank_accounts()
        if response["status"] == "success":
            bank_accounts = response["message"]
        else:
            bank_accounts = []
            print(f"Error fetching finmaks bank accounts: {response['message']}")

        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().all()
        currencies = Currency.objects.select_related().all()
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_bank_account_by_code = {b.bank_account_id: b for b in finmaks_bank_accounts if b.bank_account_id}
        currencies_dict = {c.code: c for c in currencies}
        
        BATCH_SIZE = 1000
        update_progress = 0
        create_progress = 0
        update_objs = []
        create_objs = []
        for index,bank_account in enumerate(bank_accounts):
            obj = (finmaks_bank_account_by_code.get(str(bank_account["BankAccountId"])))
            if obj:
                if bank_account["Currency"] == "TL" or bank_account["Currency"] == "YTL":
                    currency = "TRY"
                elif bank_account["AccountNo"] == '0159607':
                    currency = "TRY"
                elif bank_account["AccountNo"] == '634248135012':
                    currency = "TRY"
                else:
                    currency = bank_account["Currency"]
                obj.bank_account_id = str(bank_account["BankAccountId"]) or ""
                obj.iban = str(bank_account["IBAN"]) or ""
                obj.account_no = str(bank_account["AccountNo"]) or ""
                obj.branch_code = str(bank_account["BranchCode"]).replace("S0","") if str(bank_account["BranchCode"]) == "S01245" or str(bank_account["BranchCode"]) == "S00442" else str(bank_account["BranchCode"])
                obj.branch_name = str(bank_account["BranchName"]) or ""
                obj.finmaks_account_type = str(bank_account["FinmaksAccountType"]) or ""
                obj.balance = safe_decimal(bank_account["Balance"].replace(",", ""))
                obj.available_balance = safe_decimal(bank_account["AvailableBalance"].replace(",", ""))
                obj.over_draft = safe_decimal(bank_account["OverDraft"].replace(",", ""))
                obj.credit_risk = safe_decimal(bank_account["CreditRisk"].replace(",", ""))
                obj.blocked_balance = safe_decimal(bank_account["BlockedBalance"].replace(",", ""))
                obj.credit_limit = safe_decimal(bank_account["CreditLimit"].replace(",", ""))
                obj.currency = currencies_dict.get(currency)
                obj.currency_type = str(bank_account["CurrencyType"]) or ""
                obj.bank_name = str(bank_account["BankName"]) or ""
                obj.bank_code = str(bank_account["BankCode"]) or ""
                obj.bank_integration_info_id = str(bank_account["BankIntegrationInfoId"]) or ""
                obj.last_read_time = datetime.fromisoformat(bank_account["LastReadTime"])
                obj.status = bank_account["Status"]
                update_objs.append(obj)
                update_progress += 1
            else:
                if bank_account["Currency"] == "TL" or bank_account["Currency"] == "YTL":
                    currency = "TRY"
                elif bank_account["AccountNo"] == '0159607':
                    currency = "TRY"
                elif bank_account["AccountNo"] == '634248135012':
                    currency = "TRY"
                else:
                    currency = bank_account["Currency"]
                create_objs.append(FinmaksBankAccount(
                    company = company_obj,
                    bank_account_id = str(bank_account["BankAccountId"]) or "",
                    iban = str(bank_account["IBAN"]) or "",
                    account_no = str(bank_account["AccountNo"]) or "",
                    branch_code = str(bank_account["BranchCode"]).replace("S0","") if str(bank_account["BranchCode"]) == "S01245" or str(bank_account["BranchCode"]) == "S00442" else str(bank_account["BranchCode"]),
                    branch_name = str(bank_account["BranchName"]) or "",
                    finmaks_account_type = str(bank_account["FinmaksAccountType"]) or "",
                    balance = safe_decimal(bank_account["Balance"].replace(",", "")),
                    available_balance = safe_decimal(bank_account["AvailableBalance"].replace(",", "")),
                    over_draft = safe_decimal(bank_account["OverDraft"].replace(",", "")),
                    credit_risk = safe_decimal(bank_account["CreditRisk"].replace(",", "")),
                    blocked_balance = safe_decimal(bank_account["BlockedBalance"].replace(",", "")),
                    credit_limit = safe_decimal(bank_account["CreditLimit"].replace(",", "")),
                    currency = currencies_dict.get(currency),
                    currency_type = str(bank_account["CurrencyType"]) or "",
                    bank_name = str(bank_account["BankName"]) or "",
                    bank_code = str(bank_account["BankCode"]) or "",
                    bank_integration_info_id = str(bank_account["BankIntegrationInfoId"]) or "",
                    last_read_time = datetime.fromisoformat(bank_account["LastReadTime"]),
                    status = bank_account["Status"],
                ))
                create_progress += 1
        if update_objs:
            FinmaksBankAccount.objects.bulk_update(update_objs,[
                "bank_account_id",
                "iban",
                "account_no",
                "branch_code",
                "branch_name",
                "finmaks_account_type",
                "balance",
                "available_balance",
                "over_draft",
                "credit_risk",
                "blocked_balance",
                "credit_limit",
                "currency",
                "currency_type",
                "bank_name",
                "bank_code",
                "bank_integration_info_id",
                "last_read_time",
                "status",
            ], batch_size=BATCH_SIZE)

        if create_objs:
            FinmaksBankAccount.objects.bulk_create(create_objs, batch_size=BATCH_SIZE)

        print(f"Toplam {update_progress} finmaks banka hesapları güncellendi.")
        print(f"Toplam {create_progress} finmaks banka hesapları oluşturuldu.")
        print("--------")
    except Exception as e:
        traceback.print_exc()

@shared_task()
def fetch_finmaks_transactions(company):
    logger = logging.getLogger("django")
    try:
        response = get_finmaks_transactions()
        if response["status"] == "success":
            transactions = response["message"]
        else:
            transactions = []
            print(f"Error fetching finmaks transactions: {response['message']}")

        finmaks_transactions = FinmaksTransaction.objects.select_related().all()
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().all()
        currencies = Currency.objects.select_related().all()
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_transaction_by_code = {t.transaction_id: t for t in finmaks_transactions if t.transaction_id}
        finmaks_bank_accounts_dict = {b.bank_account_id: b for b in finmaks_bank_accounts}
        
        BATCH_SIZE = 1000
        create_progress = 0
        create_objs = []
        for index, transaction in enumerate(transactions):
            obj = (finmaks_transaction_by_code.get(str(transaction["TransactionId"])))
            if obj:
                pass
            else:
                create_objs.append(FinmaksTransaction(
                    company = company_obj,
                    bank_account = finmaks_bank_accounts_dict.get(str(transaction["InstitutionBankAccountId"])),
                    transaction_id =str(transaction["TransactionId"]) or "",
                    transaction_date = datetime.fromisoformat(transaction["TransactionDate"]),
                    explanation_field = str(transaction["ExplanationField"]) or "",
                    description = str(transaction["Description"]) or "",
                    amount = safe_decimal(transaction["Amount"].replace(",", "")),
                    sender_vkn = str(transaction["SenderVKN"]) or "",
                    sender_iban = str(transaction["SenderIBAN"]) or "",
                    sender_account_name = str(transaction["SenderAccountName"]) or "",
                    receiver_vkn = str(transaction["ReceiverVKN"]) or "",
                    receiver_iban = str(transaction["ReceiverIBAN"]) or "",
                    receipt_number = str(transaction["ReceiptNumber"]) or "",
                    value_date = parse_datetime(transaction["ValueDate"]) if isinstance(transaction["ValueDate"], str) else None,
                    transaction_type = str(transaction["TransactionType"]) or "",
                    bank_code = str(transaction["BankCode"]) or "",
                    balance = safe_decimal(transaction["Balance"].replace(",", "")),
                    firm_id = str(transaction["FirmId"]) or "",
                    firm_name =str(transaction["FirmName"]) or "",
                    #firm_merchantId = str(transaction["FirmMerchantId"]) or "",
                    firm_externalCode = str(transaction["FirmExternalCode"]) or "",
                    firm_externalId = str(transaction["FirmExternalId"]) or "",
                    #transaction_branch_code = str(transaction["TransactionBranchCode"]) or "",
                    transaction_branch_code = "",
                    #transaction_branch_name = str(transaction["TransactionBranchName"]) or "",
                    transaction_branch_name = "",
                    #firm_code = str(transaction["FirmCode"]) or "",
                    firm_code = "",
                    currency_type = str(transaction["CurrencyType"]) or "",
                    debit = str(transaction["Debit"]) or "",
                    #branch_code = str(transaction["BranchCode"]) or "",
                    branch_code = "",
                    transaction_external_id = str(transaction["TransactionExternalId"]) or "",
                    external_id_used = transaction["ExternalIdUsed"],
                    external_bank_id = str(transaction["ExternalBankId"]) or "",
                    reference_no = str(transaction["ReferenceNo"]) or "",
                    finmaks_process_type = str(transaction["FinmaksProcessType"]) or "",
                    category_name = str(transaction["CategoryName"]) or "",
                    integration_field_value = str(transaction["IntegrationFieldValue"]) or "",
                    transaction_status = str(transaction["TransactionStatus"]) or ""
                ))
                create_progress += 1
        if create_objs:
            FinmaksTransaction.objects.bulk_create(create_objs, batch_size=BATCH_SIZE)

        print(f"Toplam {create_progress} finmaks banka hereketi oluşturuldu.")
        print("--------")
    except Exception as e:
        traceback.print_exc()

@shared_task()
def post_finmaks_bank_accounts(company):
    try:
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().all()
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_bank_account_by_code = {f.bank_account_id: f for f in finmaks_bank_accounts if f.bank_account_id}
        
        previous_progress = 0
        old_obj_count = 0
        new_obj_count = 0
        for index,obj in enumerate(finmaks_bank_accounts):
            current_progress = ((index + 1)/len(finmaks_bank_accounts))*100

            if current_progress - previous_progress >= 1:
                previous_progress = current_progress
                print(f"{int(current_progress)} %")

            print(f"banka: {obj.bank_name} - banka kodu: {obj.bank_code}")

        print(f"{old_obj_count} objects updated and {new_obj_count} objects created for contracts.")

    except Exception as e:
        traceback.print_exc()

@shared_task()
def add_finekra_bank_accounts(company):
    try:
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().filter(
            Q(currency__isnull=False) &
            Q(finmaks_account_type="1") &
            Q(iban__isnull=False) &
            Q(iban__startswith="TR") &
            Q(iban__in=[
                "TR850001200962600053000709",
                "TR180001200962600058000422",
                "TR550006701000000095058720",
                "TR610006701000000014651335",
                "TR370006701000000014690373",
                "TR590006701000000042502690"
            ])
        )
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_bank_account_by_code = {f.bank_account_id: f for f in finmaks_bank_accounts if f.bank_account_id}
        
        previous_progress = 0
        old_obj_count = 0
        new_obj_count = 0
        for index,obj in enumerate(finmaks_bank_accounts):
            current_progress = ((index + 1)/len(finmaks_bank_accounts))*100

            if current_progress - previous_progress >= 1:
                previous_progress = current_progress
                print(f"{int(current_progress)} %")

            print(f"banka: {obj.bank_name} - banka kodu: {obj.bank_code}")
            
            currencies = fetch_finekra_currencies()
            currency_id = next((item["id"] for item in currencies if item["code"] == obj.currency.code), None)
            banks = fetch_finekra_banks()
            bank_id = next((item["id"] for item in banks if item["code"] == obj.bank_code), None)

            payload = {
                "iban": obj.iban if obj.iban else None,
                "balance": float(obj.balance),
                "branchCode": obj.branch_code if obj.branch_code else None,
                "branchName": obj.branch_name if obj.branch_name else None,
                "accountNumber": obj.account_no if obj.account_no else None,
                "accountSuffix": None,
                "currencyId": int(currency_id) if currency_id else None,
                "description": None,
                "name": None,
                "type": 0,
                "dueDate": None,
                "interestRate": None,
                "isCalculated": True,
                "bankId": int(bank_id) if bank_id else None,
                "creditLimit": None,
                "lastQueryDate": obj.last_read_time.isoformat().replace("+00:00", "Z") if obj.last_read_time else None,
                "availableCreditLimit": None,
                "availableCreditBalance": float(obj.available_balance),
                "availableBalance": float(obj.available_balance),
                "openDate": None,
                "creditBalance": None,
                "blockedAmount": float(obj.blocked_balance),
            }

            response = post_finekra_bank_accounts(payload)

            print(f"{obj.bank_name} - {obj.bank_code} - {obj.iban} - {obj.account_no} - {obj.currency.code}")
            print(response)

            if response["status"] == "success":
                obj.finekra_bank_account_id = response["message"]
                obj.save()

        print(f"{old_obj_count} objects updated and {new_obj_count} objects created for contracts.")

    except Exception as e:
        traceback.print_exc()

@shared_task()
def update_finekra_bank_accounts(company):
    try:
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().filter(
            Q(currency__isnull=False) &
            Q(iban__isnull=False) &
            Q(iban__startswith="TR") &
            Q(is_active=True)
        )
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_bank_account_by_code = {f.bank_account_id: f for f in finmaks_bank_accounts if f.bank_account_id}
        
        previous_progress = 0
        old_obj_count = 0
        new_obj_count = 0
        for index,obj in enumerate(finmaks_bank_accounts):
            current_progress = ((index + 1)/len(finmaks_bank_accounts))*100

            if current_progress - previous_progress >= 1:
                previous_progress = current_progress
                # print(f"{int(current_progress)} %")

            # print(f"banka: {obj.bank_name} - banka kodu: {obj.bank_code}")
            
            currencies = fetch_finekra_currencies()
            currency_id = next((item["id"] for item in currencies if item["code"] == obj.currency.code), None)
            banks = fetch_finekra_banks()
            bank_id = next((item["id"] for item in banks if item["code"] == obj.bank_code), None)

            payload = {
                "id": obj.finekra_bank_account_id if obj.finekra_bank_account_id else None,
                "iban": obj.iban if obj.iban else None,
                "balance": float(obj.balance),
                "branchCode": obj.branch_code if obj.branch_code else None,
                "branchName": obj.branch_name if obj.branch_name else None,
                "accountNumber": obj.account_no if obj.account_no else None,
                "accountSuffix": None,
                "currencyId": int(currency_id) if currency_id else None,
                "description": None,
                "name": None,
                "type": 0,
                "dueDate": None,
                "interestRate": None,
                "isCalculated": True,
                "bankId": int(bank_id) if bank_id else None,
                "creditLimit": None,
                "lastQueryDate": obj.last_read_time.isoformat().replace("+00:00", "Z") if obj.last_read_time else None,
                "availableCreditLimit": None,
                "availableCreditBalance": float(obj.available_balance),
                "availableBalance": float(obj.available_balance),
                "openDate": None,
                "creditBalance": None,
                "blockedAmount": float(obj.blocked_balance),
            }

            response = put_finekra_bank_accounts(payload)

            if response["status"] == "error":
                print(f"Error updating bank account {obj.bank_name} - {obj.bank_code} - {obj.iban} - {obj.account_no} - {obj.currency.code}: {response['message']}" )
        
        print("Successfully updated all bank accounts.")
        #     print(f"{obj.bank_name} - {obj.bank_code} - {obj.iban} - {obj.account_no} - {obj.currency.code}")
        #     print(response)

        # print(f"{old_obj_count} objects updated and {new_obj_count} objects created for contracts.")

    except Exception as e:
        traceback.print_exc()

@shared_task()
def delete_finekra_bank_accounts(company):
    try:
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().filter(currency__isnull=False,finmaks_account_type = "1",uuid="3f9561c1-49cd-49f5-81cb-a2194b4a072a")
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        finmaks_bank_account_by_code = {f.bank_account_id: f for f in finmaks_bank_accounts if f.bank_account_id}
        
        previous_progress = 0
        old_obj_count = 0
        new_obj_count = 0
        for index,obj in enumerate(finmaks_bank_accounts):
            current_progress = ((index + 1)/len(finmaks_bank_accounts))*100

            if current_progress - previous_progress >= 1:
                previous_progress = current_progress
                print(f"{int(current_progress)} %")

            print(f"banka: {obj.bank_name} - banka kodu: {obj.bank_code}")

            if obj.finekra_bank_account_id:
                response = delete_finekra_bank_account(obj.finekra_bank_account_id)

            print(f"{obj.bank_name} - {obj.bank_code} - {obj.iban} - {obj.account_no} - {obj.currency.code}")
            print(response)

        print(f"{old_obj_count} objects updated and {new_obj_count} objects created for contracts.")

    except Exception as e:
        traceback.print_exc()

@shared_task()
def remove_finekra_bank_account(company,uuid):
    try:        
        if uuid:
            response = delete_finekra_bank_account(uuid)
            print(response)
    except Exception as e:
        traceback.print_exc()

@shared_task()
def add_finmaks_bank_account_daily_record(company,BATCH_SIZE = 1000):
    try:
        finmaks_bank_accounts = FinmaksBankAccount.objects.select_related().all()
        company_obj = Company.objects.select_related().filter(id=int(company)).first()

        create_progress = 0
        create_objs = []
        for index, bank_account in enumerate(finmaks_bank_accounts):
            create_objs.append(FinmaksBankAccountDailyRecord(
                company = company_obj,
                finmaks_bank_account = bank_account,
                date = localtime().date(),
                balance = bank_account.balance,
                available_balance = bank_account.available_balance,
                over_draft = bank_account.over_draft,
                credit_risk = bank_account.credit_risk,
                blocked_balance = bank_account.blocked_balance,
                credit_limit = bank_account.credit_limit,
            ))
            create_progress += 1
        if create_objs:
            FinmaksBankAccountDailyRecord.objects.bulk_create(create_objs, batch_size=BATCH_SIZE)

        print(f"Toplam {create_progress} finmaks banka hesap günlük kaydı oluşturuldu.")
        print("--------")
    except Exception as e:
        traceback.print_exc()

@shared_task()
def set_bank_activities_date(company):
    try:
        objs=BankActivity.objects.filter(company__id=int(company), third_person_status__in=['need_document','pending','collection_denied'],bank_activities_third_persons__isnull=False)

        new_date = date.today()
        for obj in objs:
            current_date=obj.created_date
            updated_date=datetime.combine(new_date,current_date.time())
            obj.created_date=updated_date
            obj.save()
    except Exception as e:
        traceback.print_exc()

#VPOS
@shared_task()
def send_vpos_transation_to_leaseflex_test_task(uuid):
    send_vpos_transation_to_leaseflex_test(uuid)

@shared_task()
def send_vpos_transation_to_leaseflex_task(uuid):
    send_vpos_transation_to_leaseflex(uuid)

@shared_task()
def send_vpos_transation_to_leaseflex_bulk_task(company):
    if settings.DEBUG:
        print(f"DEBUG mode is on. Skipping sending VPosTransaction to Leaseflex.")
        return
    
    objs = VPosTransaction.objects.filter(company__id=int(company),status=Statuses.PENDING).order_by('process_date')
    
    if not objs.exists():
        print(f"No pending VPosTransaction found.")

    for obj in objs:
        third_person = ThirdPerson.objects.filter(
            Q(is_vpos=True) &
            Q(vpos_transactions=obj) &
            ~Q(status="cleared")
        ).first()

        if third_person:
            print(f"VPosTransaction {obj.ext_transaction_id} Leaseflex'e gönderilemedi , 3. kişi kontrolü mevcut {third_person.status}.")
            continue

        print(f"Sending VPosTransaction {obj.id} to Leaseflex...")
        sent, response_message = send_vpos_transation_to_leaseflex(obj.uuid)
        if not sent:
            obj.status = Statuses.REJECTED
            obj.last_error = response_message
            obj.save()
            print(f"Failed to send VPosTransaction {obj.ext_transaction_id}: {response_message}")
            continue

        obj.status = Statuses.SENT
        obj.response_message = response_message
        obj.save()
        print(f"VPosTransaction {obj.ext_transaction_id} sent successfully.")
