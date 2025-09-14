from django.contrib import admin, messages
from django.utils import timezone
from django.shortcuts import redirect
from django.urls import path
from django import forms
from django.template.response import TemplateResponse
from apps.hr_analytics.management.commands.generate_hr_report import Command as GenerateReportCommand

class GenerateHRReportForm(forms.Form):
    mois = forms.IntegerField(label="Mois", min_value=1, max_value=12)
    annee = forms.IntegerField(label="Année", min_value=2000, max_value=2100)

@admin.register(GenerateReportCommand)
class GenerateHRReportAdmin(admin.ModelAdmin):
    change_list_template = "admin/hr_analytics/generate_hr_report.html"
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('generate/', self.admin_site.admin_view(self.generate_report_view), name="generate_hr_report"),
        ]
        return custom_urls + urls

    def generate_report_view(self, request):
        context = dict(
            self.admin_site.each_context(request),
        )
        if request.method == "POST":
            form = GenerateHRReportForm(request.POST)
            if form.is_valid():
                mois = form.cleaned_data["mois"]
                annee = form.cleaned_data["annee"]
                try:
                    cmd = GenerateReportCommand()
                    cmd.handle(mois=mois, annee=annee)
                    messages.success(request, f"Rapport généré pour {mois}/{annee}!")
                except Exception as e:
                    messages.error(request, f"Erreur génération rapport : {e}")
                return redirect("..")
        else:
            form = GenerateHRReportForm()
        context["form"] = form
        return TemplateResponse(request, "admin/hr_analytics/generate_hr_report.html", context)
