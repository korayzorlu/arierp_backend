from django.contrib import admin
from django import forms

from .models import Lease,Installment,BankActivity,BankActivityLease

# Register your models here.

@admin.register(Lease)
class LeaseAdmin(admin.ModelAdmin):
    list_display = ["company","partner","lease_id","code","project","block","unit","real_estate","activation_date","notary_public_date","installment_amount","transfer_amount","paid_amount","lease_status","lease_status_update_date"]
    list_display_links = ["code"]
    search_fields = ["company__name","lease_id","code","contract__partner__name","activation_date","notary_public_date","block","unit","real_estate__unit"]
    list_filter = []
    inlines = []
    ordering = ["-activation_date"]
    autocomplete_fields = ["contract","vendor","item","real_estate","status"]
    
    def company(self,obj):
        return obj.company.name if obj.company else ""
    
    def real_estate(self,obj):
        return obj.real_estate.unit if obj.real_estate else ""
    
    def partner(self,obj):
        return obj.contract.partner.name if obj.contract and obj.contract.partner else ""
    
    def project(self,obj):
        return obj.contract.project if obj.contract else ""
    
    class Meta:
        model = Lease

@admin.register(Installment)
class InstallmentAdmin(admin.ModelAdmin):
    list_display = ["company","lease","amount","principal","payment_date","sequency"]
    list_display_links = ["lease"]
    search_fields = ["company__name","lease__code","payment_date"]
    list_filter = []
    inlines = []
    ordering = ["lease__code","sequency"]
    
    def company(self,obj):
        return obj.company.name if obj.company else ""
    
    def lease(self,obj):
        return obj.lease.code if obj.lease else ""
    
    class Meta:
        model = Installment

@admin.register(BankActivity)
class BankActivityAdmin(admin.ModelAdmin):
    list_display = ["company","bank_account_no","third_person_status","amount","currency","description","tc_vkn_no","cross_bank_account_no","created_date"]
    list_display_links = ["amount"]
    search_fields = ["company__name","bank_account_no","third_person_status","amount","currency__code","description","tc_vkn_no","cross_bank_account_no"]
    list_filter = []
    inlines = []
    ordering = ["-updated_date"]
    autocomplete_fields = ["currency","finmaks_transaction"]
    
    def company(self,obj):
        return obj.company.name if obj.company else ""
    
    def currency(self,obj):
        return obj.currency.code if obj.currency else ""
    
    class Meta:
        model = BankActivity

@admin.register(BankActivityLease)
class BankActivityLeaseAdmin(admin.ModelAdmin):
    list_display = ["company","bank_activity","lease"]
    list_display_links = ["bank_activity"]
    search_fields = ["company__name","bank_activity__uuid","lease__code"]
    list_filter = []
    inlines = []
    ordering = ["-created_date"]
    autocomplete_fields = ["bank_activity","lease"]
    
    def company(self,obj):
        return obj.company.name if obj.company else ""
    
    def bank_activity(self,obj):
        return obj.bank_activity.uuid if obj.bank_activity else ""
    
    def lease(self,obj):
        return obj.lease.code if obj.lease else ""
    
    class Meta:
        model = BankActivityLease