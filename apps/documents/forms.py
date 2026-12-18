from django import forms
from .models import CourtCase, DocumentType, Department


class DocumentForm(forms.Form):
    external_id = forms.CharField(max_length=128, required=False, label="Внешний идентификатор")
    document_number = forms.CharField(max_length=128, label="Номер документа")
    document_type_code = forms.CharField(max_length=32, label="Код типа документа")
    case_number = forms.CharField(max_length=64, label="Номер судебного дела")
    department_code = forms.CharField(max_length=16, label="Код ведомства")
    direction = forms.ChoiceField(
        choices=[("OUTGOING", "Исходящий"), ("INCOMING", "Входящий")],
        label="Направление",
    )
    document_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="Дата документа"
    )
    due_at = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), label="Контрольный срок")
    source = forms.CharField(max_length=32, initial="MANUAL", label="Источник")
    description = forms.CharField(
        required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 3}),
        label="Примечание", help_text="Не более 500 символов."
    )

    def clean(self):
        cleaned = super().clean()
        lookups = [
            ("case_number", CourtCase, "case_number"),
            ("document_type_code", DocumentType, "code"),
            ("department_code", Department, "code"),
        ]
        for field, model, key in lookups:
            value = cleaned.get(field)
            if value and not model.objects.filter(**{key: value}).exists():
                self.add_error(field, "Значение отсутствует в справочнике")
        return cleaned
