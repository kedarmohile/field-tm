"""Isolated regression tests for the survey form upload accessibility contract."""

import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader, StrictUndefined


class FormMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def find(self, tag, **attrs):
        return [
            element
            for name, element in self.elements
            if name == tag
            and all(element.get(key) == value for key, value in attrs.items())
        ]


class SurveyUploadAccessibilityTests(unittest.TestCase):
    def setUp(self):
        templates = Path(__file__).resolve().parents[1] / "app" / "templates"
        env = Environment(
            loader=FileSystemLoader(templates),
            autoescape=True,
            undefined=StrictUndefined,
        )
        template = env.get_template("partials/project_details/update_form_section.html")
        self.html = template.render(project=SimpleNamespace(id=42), _=lambda text: text)
        self.markup = FormMarkup()
        self.markup.feed(self.html)
        (self.upload,) = self.markup.find("input", type="file", name="xlsform")

    def test_upload_label_targets_file_input(self):
        input_id = self.upload.get("id")
        self.assertTrue(input_id)
        self.assertEqual(len(self.markup.find("label", **{"for": input_id})), 1)
        self.assertIn("Survey form</label>", self.html)

    def test_upload_identifies_help_text(self):
        help_id = self.upload.get("aria-describedby")
        self.assertTrue(help_id)
        self.assertEqual(len(self.markup.find("p", id=help_id)), 1)
        self.assertIn("Only include your survey questions", self.html)

    def test_upload_status_announces_updates(self):
        (status,) = self.markup.find("div", id="update-form-status")
        self.assertEqual(status.get("role"), "status")
        self.assertEqual(status.get("aria-live"), "polite")

    def test_existing_upload_contract_is_preserved(self):
        self.assertEqual(self.upload.get("accept"), ".xls,.xlsx")
        self.assertIn("required", self.upload)
        (form,) = self.markup.find("form", **{"hx-post": "/projects/42/form"})
        self.assertEqual(form.get("hx-target"), "#update-form-status")
        self.assertEqual(form.get("hx-encoding"), "multipart/form-data")
        self.assertTrue(form.get("hx-confirm"))


if __name__ == "__main__":
    unittest.main()
