from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from apps.documents.forms import DocumentForm


class DescriptionLengthTests(SimpleTestCase):
    def test_description_length_boundary(self):
        field = DocumentForm().fields["description"]
        self.assertEqual(field.clean(""), "")
        self.assertEqual(field.clean("x" * 500), "x" * 500)
        with self.assertRaises(ValidationError):
            field.clean("x" * 501)
        self.assertEqual(str(field.widget.attrs["maxlength"]), "500")
