from django.core.validators import EMPTY_VALUES
from django.db.models import QuerySet, Q
from django.db.models.functions import Lower,Upper
from django.http import JsonResponse, FileResponse, HttpResponse
from rest_framework import generics
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework_datatables.filters import DatatablesFilterBackend

from django_filters.rest_framework import DjangoFilterBackend, FilterSet
from django_filters import CharFilter
from rest_framework.response import Response
from rest_framework_datatables_editor.viewsets import DatatablesEditorModelViewSet, EditorModelMixin
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.pagination import LimitOffsetPagination

from core.permissions import SubscriptionPermission,BlockBrowserAccessPermission,RequireCustomHeaderPermission

from .serializers import *
from django.db.models import IntegerField, DateField, Max
from django.db.models.functions import Cast

from .filters import *
from common.models import ExportProcess
from common.utils.export_utils import BaseExporter
from common.utils.websocket_utils import send_alert

import json

class QueryListAPIView(generics.ListAPIView):
    def get_queryset(self):
        if self.request.GET.get('format', None) == 'datatables':
            self.filter_backends = (OrderingFilter, DatatablesFilterBackend, DjangoFilterBackend)
            return super().get_queryset()
        queryset = self.queryset

        # check the start index is integer
        try:
            start = self.request.GET.get('start')
            start = int(start) if start else None
        # else make it None
        except ValueError:
            start = None

        # check the end index is integer
        try:
            end = self.request.GET.get('end')
            end = int(end) if end else None
        # else make it None
        except ValueError:
            end = None

        # skip filters and sorting if they are not exists in the model to ensure security
        accepted_filters = {}
        # loop fields of the model
        for field in queryset.model._meta.get_fields():
            # if field exists in request, accept it
            if field.name in dict(self.request.GET):
                accepted_filters[field.name] = dict(self.request.GET)[field.name]
            # if field exists in sorting parameter's value, accept it

        filters = {}

        for key, value in accepted_filters.items():
            if any(val in value for val in EMPTY_VALUES):
                if queryset.model._meta.get_field(key).null:
                    filters[key + '__isnull'] = True
                else:
                    filters[key + '__exact'] = ''
            else:
                filters[key + '__in'] = value
        if isinstance(queryset, QuerySet):
            # Ensure queryset is re-evaluated on each request.
            queryset = queryset.all().filter(**filters)[start:end]
        return queryset

    @property
    def paginator(self):
        """
        The paginator instance associated with the view, or `None`.
        """
        if not hasattr(self, '_paginator'):
            if self.pagination_class is None:
                self._paginator = None
            elif self.request.GET.get('format', None) == 'datatables':
                self._paginator = self.pagination_class()
            else:
                self._paginator = None
        return self._paginator

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 100

class DatatablesPagination(LimitOffsetPagination):
    default_limit = 50
    limit_query_param = 'length'
    offset_query_param = 'start'

    def get_paginated_response(self, data):
        return Response({
            'draw': int(self.request.query_params.get('draw', 0)),
            'recordsTotal': self.count,
            'recordsFiltered': self.count,
            'data': data
        })

class SectorFilter(FilterSet):
    uuid = CharFilter(method = 'filter_uuid')
    code = CharFilter(method = 'filter_code')
    name = CharFilter(method = 'filter_name')

    class Meta:
        model = Sector
        fields = ['uuid','code','name']

    def filter_uuid(self, queryset, uuid, value):
        return queryset.filter(uuid = value)
    
    def filter_code(self, queryset, code, value):
        return queryset.filter(code = value)
    
    def filter_name(self, queryset, name, value):
        return queryset.annotate(lowercase=Lower('name'),uppercase=Upper('name')).filter(Q(lowercase__icontains = value) | Q(uppercase__icontains = value))
    
class SectorList(ModelViewSet, QueryListAPIView):
    serializer_class = SectorListSerializer
    filterset_class = SectorFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    pagination_class = DatatablesPagination
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        active_company_uuid = self.request.query_params.get('active_company')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()

        custom_related_fields = ["company"]

        queryset = Sector.objects.select_related(*custom_related_fields).filter(company = active_company.company if active_company else None).order_by("name")

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["code","name","main_sector_code","match_code","kkbmb_sector_code"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)
        return queryset

class SgkJobList(ModelViewSet, QueryListAPIView):
    serializer_class = SgkJobListSerializer
    filterset_class = SgkJobFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    pagination_class = DatatablesPagination
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        active_company_uuid = self.request.query_params.get('ac')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()

        custom_related_fields = ["company"]

        queryset = SgkJob.objects.select_related(*custom_related_fields).filter(company = active_company.company if active_company else None).order_by("sgk_job_id")

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["sgk_job_id","sgk_job_code","description"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)
        return queryset

class PartnerFilter(FilterSet):
    uuid = CharFilter(method = 'filter_uuid')
    customerCode = CharFilter(method = 'filter_customer_code')
    customer_type = CharFilter(method = 'filter_customer_type')
    crmCode = CharFilter(method = 'filter_crm_code')
    tcVknNo = CharFilter(method = 'filter_tc_vkn_no')
    types = CharFilter(method = 'filter_types')
    name = CharFilter(method = 'filter_name')
    country_name = CharFilter(method = 'filter_country')
    kep = CharFilter(field_name = 'kep', lookup_expr = 'contains')
    is_turkkep = CharFilter(method='filter_is_turkkep')
    partner_notes = CharFilter(method = 'filter_partner_notes')


    class Meta:
        model = Partner
        fields = ['uuid','types','name','crm_code','customer_code','customer_type','is_commercial','tc_vkn_no']

    def filter_uuid(self, queryset, uuid, value):
        return queryset.filter(uuid = value)
    
    def filter_customer_code(self, queryset, customer_code, value):
        return queryset.filter(customer_code = value)

    def filter_crm_code(self, queryset, crm_code, value):
        return queryset.filter(crm_code = value)
    
    def filter_tc_vkn_no(self, queryset, tc_vkn_no, value):
        return queryset.filter(tc_vkn_no = value)
    
    def filter_types(self, queryset, types, value):
        if value == 'all':
            return queryset
        return queryset.filter(types__contains = [value])
    
    def filter_name(self, queryset, name, value):
        return queryset.annotate(lowercase=Lower('name'),uppercase=Upper('name')).filter(Q(lowercase__icontains = value) | Q(uppercase__icontains = value))
    
    def filter_country(self, queryset, country, value):
        return queryset.annotate(lowercase=Lower('country__name'),uppercase=Upper('country__name')).filter(Q(lowercase__icontains = value) | Q(uppercase__icontains = value))
    
    def filter_customer_type(self, queryset, customer_type, value):
        return queryset.filter(customer_type = value)
    
    def filter_is_turkkep(self, queryset, is_turkkep, value):
        if value == "true":
            value = True
        elif value == "false":
            value = False
        elif value == "all":
            return queryset
        return queryset.filter(is_turkkep = value)

    def filter_partner_notes(self, queryset, partner_notes, value):
        if value == "true":
            return queryset.annotate(note_count=Count('partner_partner_notes')).filter(note_count__gt=0)
        elif value == "false":
            return queryset.annotate(note_count=Count('partner_partner_notes')).filter(note_count__lte=0)
        else:
            return queryset

    
class PartnerList(ModelViewSet, QueryListAPIView):
    serializer_class = PartnerListSerializer
    filterset_class = PartnerFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    pagination_class = DatatablesPagination
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        active_company_uuid = self.request.query_params.get('active_company')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()

        custom_related_fields = ["company","country"]

        # crm_code alanını integer olarak sıralamak için annotate ile dönüştür

        queryset = Partner.objects.select_related(*custom_related_fields).filter(
            company=active_company.company if active_company else None
        ).annotate(
            crm_code_int=Cast('crm_code', IntegerField())
        ).order_by('crm_code_int')

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["name","formal_name","company__name","tc_vkn_no","country__name"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)

        # self.get_export(queryset)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        if self.request.query_params.get('export'):
            self.get_export(queryset)
        return super().list(request, *args, **kwargs)

    def get_params(self):
        filter_params = [{param:self.request.query_params.get(param)} for param in self.request.query_params.keys() if param in list(self.filterset_class.base_filters.keys())]
        
        return filter_params

    def get_export(self,queryset):
        if ExportProcess.objects.filter(user=self.request.user,model_name="Partner",status__in=["pending","in_progress"]).exists():
            return JsonResponse({'message':'Bu tablo için başka bir dışarı aktarma işlemi devam ediyor! Lütfen bekleyin.','status':'error'}, status=400)

        exporter = BaseExporter(
            user_id=self.request.user.id,
            app="partners",
            model_name="Partner",
            file_name=f"{datetime.today().strftime('%d-%m-%Y')}-partner-listesi.xlsx",
            export_url="/partners/partners_excel",
            queryset=queryset
        )

        send_alert({"message":"Excel dosyası hazırlanıyor...",'status':'success'},room=f"private_{self.request.user.id}")
            
        exporter.start_export()

        return HttpResponse(status=200)
        
class PartnerNoteList(ModelViewSet, QueryListAPIView):
    serializer_class = PartnerNoteListSerializer
    filterset_class = PartnerNoteFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    pagination_class = DatatablesPagination
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        active_company_uuid = self.request.query_params.get('ac')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()

        custom_related_fields = ["company","user"]

        # crm_code alanını integer olarak sıralamak için annotate ile dönüştür

        queryset = PartnerNote.objects.select_related(*custom_related_fields).filter(
            company=active_company.company if active_company else None
        ).order_by('-created_date')

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["user__get_full_name","title","text"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)
        return queryset
    
class PartnerFinancialProfileList(ModelViewSet, QueryListAPIView):
    serializer_class = PartnerFinancialProfileListSerializer
    filterset_class = PartnerFinancialProfileFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    ordering = ['-last_signature_date']
    # pagination_class = DatatablesPagination
    def get_pagination_class(self):
        paginate = self.request.query_params.get('paginate')
        if paginate == 'false':
            return None
        return DatatablesPagination

    @property
    def pagination_class(self):
        return self.get_pagination_class()
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        if hasattr(self, '_cached_queryset'):
            return self._cached_queryset
        active_company_uuid = self.request.query_params.get('ac')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()
        ordering = self.request.query_params.get('ordering')
        
        custom_related_fields = ["company","partner"]

        queryset = PartnerFinancialProfile.objects.select_related(*custom_related_fields).filter(
            Q(company = active_company.company if active_company else None)
        ).annotate(
            crm_code_int=Cast('partner__crm_code', IntegerField()),
            last_signature_date=Max(
                'partner__partner_contracts__contract_leases__signature_date',
                output_field=DateField(),
            ),
        ).filter(
            last_signature_date__isnull=False
        ).exclude(
            Q(partner__types__contains=['special'])
        ).order_by('-last_signature_date')

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["partner__name","partner__crm_code","partner__tc_vkn_no"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)
        self._cached_queryset = queryset
        return queryset


class PartnerScoreList(ModelViewSet, QueryListAPIView):
    serializer_class = PartnerScoreListSerializer
    filterset_class = PartnerScoreFilter
    filter_backends = [OrderingFilter,DjangoFilterBackend]
    ordering_fields = '__all__'
    ordering = ['crm_code_int']
    # pagination_class = DatatablesPagination
    def get_pagination_class(self):
        paginate = self.request.query_params.get('paginate')
        if paginate == 'false':
            return None
        return DatatablesPagination

    @property
    def pagination_class(self):
        return self.get_pagination_class()
    required_subscription = "free"
    permission_classes = [SubscriptionPermission]
    
    def get_queryset(self):
        if hasattr(self, '_cached_queryset'):
            return self._cached_queryset
        active_company_uuid = self.request.query_params.get('ac')
        active_company = self.request.user.user_companies.filter(uuid = active_company_uuid).first()
        ordering = self.request.query_params.get('ordering')
        
        custom_related_fields = ["company","partner"]

        queryset = PartnerScore.objects.select_related(*custom_related_fields).filter(
            Q(company = active_company.company if active_company else None)
        ).annotate(
            crm_code_int=Cast('partner__crm_code', IntegerField())
        ).exclude(
            Q(partner__types__contains=['special'])
        ).order_by('crm_code_int')

        query = self.request.query_params.get('search[value]', None)
        if query:
            search_fields = ["partner__name","partner__crm_code","partner__tc_vkn_no"]
            
            q_objects = Q()
            for field in search_fields:
                q_objects |= Q(**{f"{field}__icontains": query})
            
            queryset = queryset.filter(q_objects)
        self._cached_queryset = queryset
        return queryset

