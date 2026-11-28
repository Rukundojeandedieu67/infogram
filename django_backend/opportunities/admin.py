from django.contrib import admin

from .models import Audience, Opportunity, OpportunityStatusHistory, Source


class OpportunityStatusHistoryInline(admin.TabularInline):
    model = OpportunityStatusHistory
    fields = ("previous_status", "new_status", "changed_by", "changed_at")
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Audience)
class AudienceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "display_order")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("name", "source_type", "country_code", "is_approved", "updated_at")
    list_filter = ("source_type", "country_code", "is_approved")
    search_fields = ("name", "website")
    readonly_fields = ("created_at", "updated_at")

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            fields.append("is_approved")
        return tuple(fields)


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "kind",
        "country",
        "region",
        "status",
        "source",
        "deadline",
    )
    list_filter = ("status", "kind", "region", "is_ai_generated")
    search_fields = ("title", "organization", "country", "summary", "source_url")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at", "published_at")
    autocomplete_fields = ("source",)
    filter_horizontal = ("audiences",)
    inlines = (OpportunityStatusHistoryInline,)

    def save_model(self, request, obj, form, change):
        previous_status = (
            Opportunity.objects.filter(pk=obj.pk)
            .values_list("status", flat=True)
            .first()
            if change
            else ""
        )
        if not obj.pk and not obj.created_by_id:
            obj.created_by = request.user
        if obj.status == Opportunity.Status.PUBLISHED:
            obj.full_clean()
        super().save_model(request, obj, form, change)
        if previous_status != obj.status:
            OpportunityStatusHistory.objects.create(
                opportunity=obj,
                previous_status=previous_status,
                new_status=obj.status,
                changed_by=request.user,
            )
