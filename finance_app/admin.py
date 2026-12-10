"""
FinanceHub Admin Configuration
Fully customized Django admin for NBFC finance platform
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils import timezone
from django.db.models import Sum, Count
from .models import (
    Branch, CustomerProfile, LoanProduct, GoldPledge,
    CreditScore, LoanApplication, EMISchedule,
    Transaction, Document, Notification, Insurance, Testimonial
)


IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp')


def _render_file_preview(file_field, max_size=120):
    """Render an inline image thumbnail or clickable file link for Django admin."""
    if not file_field:
        return mark_safe('<span style="color:#888;">No file uploaded</span>')
    url = file_field.url
    name = file_field.name.lower()
    if name.endswith(IMAGE_EXTENSIONS):
        return format_html(
            '<a href="{0}" target="_blank" title="Open full size">'
            '<img src="{0}" style="max-height:{1}px; max-width:{1}px; border-radius:6px; '
            'border:1px solid #ddd; object-fit:cover; display:block; margin-bottom:4px;" />'
            '<span style="font-size:11px;">Open full image ↗</span></a>',
            url, max_size
        )
    return format_html(
        '<a href="{}" target="_blank" style="font-weight:600;">📄 View / Download File ↗</a>',
        url
    )


# ─────────────────────────────────────────
# BRANCH ADMIN
# ─────────────────────────────────────────

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display    = ['code', 'name', 'city', 'state', 'manager_name', 'is_active', 'created_at']
    list_filter     = ['state', 'is_active']
    search_fields   = ['code', 'name', 'city', 'manager_name']
    list_editable   = ['is_active']
    ordering        = ['state', 'name']
    fieldsets = (
        ('Branch Info', {'fields': ('code', 'name', 'is_active')}),
        ('Location', {'fields': ('address', 'city', 'state', 'pincode')}),
        ('Contact', {'fields': ('phone', 'email', 'manager_name')}),
    )


# ─────────────────────────────────────────
# CUSTOMER PROFILE ADMIN
# ─────────────────────────────────────────

class DocumentInline(admin.TabularInline):
    model   = Document
    extra   = 0
    fields  = ['document_type', 'file_preview', 'file', 'status', 'remarks', 'uploaded_at']
    readonly_fields = ['file_preview', 'uploaded_at']

    def file_preview(self, obj):
        return _render_file_preview(obj.file, max_size=110)
    file_preview.short_description = 'Preview'

class CreditScoreInline(admin.TabularInline):
    model   = CreditScore
    extra   = 0
    fields  = ['bureau', 'score', 'fetched_at', 'report_number']
    readonly_fields = ['fetched_at']

@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display  = ['customer_id_short', 'full_name', 'phone', 'city', 'kyc_status_badge',
                     'uploaded_docs_summary', 'active_loans_count', 'created_at']
    list_filter   = ['kyc_status', 'gender', 'employment_type', 'state', 'branch']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone', 'pan_number', 'aadhaar_number']
    readonly_fields = ['customer_id', 'photo_preview', 'created_at', 'updated_at']
    inlines       = [DocumentInline, CreditScoreInline]
    actions       = ['verify_kyc', 'reject_kyc']
    fieldsets = (
        ('User Account', {'fields': ('user', 'customer_id')}),
        ('Personal Info', {'fields': ('phone', 'alternate_phone', 'date_of_birth', 'gender', 'photo', 'photo_preview')}),
        ('Address', {'fields': ('address_line1', 'address_line2', 'city', 'state', 'pincode')}),
        ('KYC', {'fields': ('aadhaar_number', 'pan_number', 'kyc_status', 'kyc_verified_at')}),
        ('Financial', {'fields': ('annual_income', 'employment_type', 'employer_name')}),
        ('Branch', {'fields': ('branch',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def photo_preview(self, obj):
        file_field = obj.photo
        if not file_field:
            photo_doc = obj.documents.filter(document_type='PHOTO').first()
            if photo_doc:
                file_field = photo_doc.file
        return _render_file_preview(file_field, max_size=140)
    photo_preview.short_description = 'Photo Preview'

    def uploaded_docs_summary(self, obj):
        docs = obj.documents.all()
        if not docs.exists():
            return mark_safe('<span style="color:#999;">None</span>')
        labels = [f"{d.get_document_type_display()} ({d.status})" for d in docs]
        return ", ".join(labels)
    uploaded_docs_summary.short_description = 'Documents'

    def customer_id_short(self, obj):
        return str(obj.customer_id)[:8].upper() + '...'
    customer_id_short.short_description = 'Customer ID'

    def full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    full_name.short_description = 'Name'

    def kyc_status_badge(self, obj):
        colors = {'VERIFIED': 'green', 'PENDING': 'orange', 'REJECTED': 'red'}
        color = colors.get(obj.kyc_status, 'gray')
        return format_html('<span style="color:{}; font-weight:bold;">●  {}</span>',
                           color, obj.get_kyc_status_display())
    kyc_status_badge.short_description = 'KYC'

    def active_loans_count(self, obj):
        count = obj.loan_applications.filter(status='ACTIVE').count()
        return format_html('<span style="color: #1976d2; font-weight:bold;">{}</span>', count)
    active_loans_count.short_description = 'Active Loans'

    def verify_kyc(self, request, queryset):
        queryset.update(kyc_status='VERIFIED', kyc_verified_at=timezone.now())
        Document.objects.filter(customer__in=queryset).update(
            status='APPROVED', verified_at=timezone.now(), verified_by=request.user
        )
    verify_kyc.short_description = "✅ Verify KYC & approve uploaded documents"

    def reject_kyc(self, request, queryset):
        queryset.update(kyc_status='REJECTED', kyc_verified_at=None)
    reject_kyc.short_description = "❌ Reject KYC for selected customers"


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display    = ['customer', 'document_type', 'file_preview', 'status', 'uploaded_at', 'verified_by']
    list_filter     = ['status', 'document_type', 'uploaded_at']
    list_editable   = ['status']
    search_fields   = ['customer__user__username', 'customer__user__first_name', 'customer__phone',
                       'customer__aadhaar_number', 'customer__pan_number']
    readonly_fields = ['file_preview', 'uploaded_at', 'verified_at']
    actions         = ['approve_documents', 'reject_documents']
    fieldsets = (
        ('Document Details', {'fields': ('customer', 'loan', 'document_type', 'file', 'file_preview')}),
        ('Verification', {'fields': ('status', 'verified_by', 'verified_at', 'remarks', 'uploaded_at')}),
    )

    def file_preview(self, obj):
        return _render_file_preview(obj.file, max_size=140)
    file_preview.short_description = 'Preview'

    def approve_documents(self, request, queryset):
        queryset.update(status='APPROVED', verified_at=timezone.now(), verified_by=request.user)
    approve_documents.short_description = "✅ Approve selected documents"

    def reject_documents(self, request, queryset):
        queryset.update(status='REJECTED', verified_at=timezone.now(), verified_by=request.user)
    reject_documents.short_description = "❌ Reject selected documents"


# ─────────────────────────────────────────
# LOAN PRODUCT ADMIN
# ─────────────────────────────────────────

@admin.register(LoanProduct)
class LoanProductAdmin(admin.ModelAdmin):
    list_display  = ['icon', 'name', 'loan_type', 'min_amount', 'max_amount',
                     'base_interest_rate', 'min_tenure_months', 'max_tenure_months', 'is_active']
    list_filter     = ['loan_type', 'is_active']
    search_fields   = ['name']
    list_editable   = ['is_active', 'base_interest_rate']
    fieldsets = (
        ('Product Info', {'fields': ('name', 'loan_type', 'icon', 'description', 'is_active')}),
        ('Loan Limits', {'fields': ('min_amount', 'max_amount', 'min_tenure_months', 'max_tenure_months')}),
        ('Rates & Fees', {'fields': ('base_interest_rate', 'processing_fee_pct', 'prepayment_penalty')}),
        ('Features & Documents', {'fields': ('features', 'eligibility', 'documents_required')}),
    )


# ─────────────────────────────────────────
# GOLD PLEDGE ADMIN
# ─────────────────────────────────────────

@admin.register(GoldPledge)
class GoldPledgeAdmin(admin.ModelAdmin):
    list_display  = ['pledge_id_short', 'description', 'gold_purity', 'net_weight_g',
                     'market_value', 'pledge_value', 'is_released', 'pledged_at']
    list_filter   = ['is_released', 'gold_purity']
    search_fields = ['description', 'appraised_by']
    readonly_fields = ['pledge_id', 'pledged_at']

    def pledge_id_short(self, obj):
        return str(obj.pledge_id)[:8].upper()
    pledge_id_short.short_description = 'Pledge ID'


# ─────────────────────────────────────────
# LOAN APPLICATION ADMIN
# ─────────────────────────────────────────

class EMIScheduleInline(admin.TabularInline):
    model         = EMISchedule
    extra         = 0
    fields        = ['emi_number', 'due_date', 'emi_amount', 'principal_amt',
                     'interest_amt', 'outstanding_bal', 'is_paid', 'paid_date']
    readonly_fields = ['emi_number', 'principal_amt', 'interest_amt', 'outstanding_bal']

class TransactionInline(admin.TabularInline):
    model         = Transaction
    extra         = 0
    fields        = ['transaction_type', 'amount', 'payment_mode', 'status', 'processed_at']
    readonly_fields = ['transaction_id', 'processed_at']

@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    list_display  = ['reference_number', 'customer_name', 'product', 'requested_amount',
                     'status_badge', 'loan_officer', 'applied_at']
    list_filter   = ['status', 'product__loan_type', 'branch', 'applied_at']
    search_fields = ['reference_number', 'customer__user__first_name',
                     'customer__user__last_name', 'customer__phone']
    readonly_fields = ['application_id', 'reference_number', 'applied_at',
                       'approved_at', 'disbursed_at', 'closed_at']
    inlines       = [EMIScheduleInline, TransactionInline]
    date_hierarchy = 'applied_at'
    fieldsets = (
        ('Application', {'fields': ('application_id', 'reference_number', 'customer', 'product', 'branch')}),
        ('Loan Details', {'fields': ('requested_amount', 'approved_amount', 'disbursed_amount',
                                     'tenure_months', 'interest_rate', 'emi_amount', 'first_emi_date')}),
        ('Status', {'fields': ('status', 'loan_purpose', 'remarks', 'rejection_reason')}),
        ('Gold Loan', {'fields': ('gold_pledge',), 'classes': ('collapse',)}),
        ('Officers', {'fields': ('loan_officer', 'approved_by')}),
        ('Timestamps', {'fields': ('applied_at', 'approved_at', 'disbursed_at', 'closed_at'),
                        'classes': ('collapse',)}),
    )
    actions = ['approve_loans', 'reject_loans']

    def customer_name(self, obj):
        return obj.customer.user.get_full_name()
    customer_name.short_description = 'Customer'

    def status_badge(self, obj):
        color_map = {
            'DRAFT': '#9e9e9e', 'SUBMITTED': '#2196f3', 'UNDER_REVIEW': '#ff9800',
            'APPROVED': '#4caf50', 'DISBURSED': '#00bcd4', 'ACTIVE': '#1976d2',
            'CLOSED': '#607d8b', 'REJECTED': '#f44336', 'DEFAULTED': '#b71c1c'
        }
        color = color_map.get(obj.status, '#gray')
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:12px;font-size:11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def approve_loans(self, request, queryset):
        queryset.filter(status='UNDER_REVIEW').update(
            status='APPROVED', approved_at=timezone.now(), approved_by=request.user
        )
    approve_loans.short_description = "✅ Approve selected loans"

    def reject_loans(self, request, queryset):
        queryset.exclude(status__in=['ACTIVE', 'CLOSED', 'DISBURSED']).update(status='REJECTED')
    reject_loans.short_description = "❌ Reject selected loans"


# ─────────────────────────────────────────
# TRANSACTION ADMIN
# ─────────────────────────────────────────

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ['transaction_id_short', 'loan', 'transaction_type', 'amount',
                     'payment_mode', 'status_badge', 'processed_at']
    list_filter   = ['transaction_type', 'status', 'payment_mode', 'processed_at']
    search_fields = ['loan__reference_number', 'reference_number']
    readonly_fields = ['transaction_id', 'processed_at']
    date_hierarchy = 'processed_at'

    def transaction_id_short(self, obj):
        return str(obj.transaction_id)[:8].upper()
    transaction_id_short.short_description = 'Txn ID'

    def status_badge(self, obj):
        colors = {'PENDING': 'orange', 'SUCCESS': 'green', 'FAILED': 'red', 'REVERSED': 'purple'}
        return format_html('<b style="color:{}">● {}</b>', colors.get(obj.status, 'gray'), obj.status)
    status_badge.short_description = 'Status'


# ─────────────────────────────────────────
# NOTIFICATION ADMIN
# ─────────────────────────────────────────

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display  = ['customer', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter   = ['notification_type', 'is_read', 'created_at']
    search_fields = ['customer__user__first_name', 'title']
    list_editable = ['is_read']


# ─────────────────────────────────────────
# INSURANCE ADMIN
# ─────────────────────────────────────────

@admin.register(Insurance)
class InsuranceAdmin(admin.ModelAdmin):
    list_display  = ['policy_number', 'loan', 'provider', 'coverage_amount', 'premium_amount',
                     'start_date', 'end_date', 'is_active']
    list_filter   = ['is_active', 'provider']
    search_fields = ['policy_number', 'loan__reference_number']


# ─────────────────────────────────────────
# TESTIMONIAL ADMIN
# ─────────────────────────────────────────

@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display  = ['author_name', 'author_detail', 'stars_preview', 'display_order', 'is_active', 'created_at']
    list_filter   = ['is_active', 'rating']
    list_editable = ['display_order', 'is_active']
    search_fields = ['author_name', 'author_detail', 'quote']
    ordering      = ['display_order', '-created_at']

    def stars_preview(self, obj):
        return format_html('<span style="color:#d46128;font-size:14px;">{}</span>', obj.stars_display)
    stars_preview.short_description = 'Rating'
