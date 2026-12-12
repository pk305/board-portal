"""Entity types and committee kinds are configurable lists (document 02, M02-R5)."""
import json

from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.core.models import ListOption

PW = "S3cure-pass-123"


@override_settings(MFA_REQUIRED=False)
class ListOptionTest(TestCase):
    def setUp(self):
        User.objects.create_user("sec@example.com", PW, first_name="G", last_name="Sec", role="COMPANY_SECRETARY")
        r = self.gql("mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }",
                     {"e": "sec@example.com", "p": PW})
        self.token = r["data"]["login"]["accessToken"]

    def gql(self, query, variables=None, token=None):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json", **headers).json()

    def create_entity(self, etype):
        return self.gql('mutation($t:String!){ createEntity(data:{name:"X Ltd", entityType:$t}){ entityTypeLabel } }',
                        {"t": etype}, self.token)

    def test_defaults_are_the_group_types_without_insurers(self):
        codes = set(ListOption.objects.filter(list_name="ENTITY_TYPE").values_list("code", flat=True))
        self.assertEqual(codes, {"HOLDING", "INSURANCE_BROKER", "REINSURANCE_BROKER", "ACTUARIAL", "INVESTMENT", "TECHNOLOGY"})
        self.assertIn("errors", self.create_entity("GENERAL_INSURER"))

    def test_admin_adds_and_deactivates_a_type(self):
        save = "mutation($d:ListOptionInput!){ saveListOption(data:$d){ code isActive } }"
        r = self.gql(save, {"d": {"listName": "ENTITY_TYPE", "code": "pension_admin", "label": "Pension administrator"}}, self.token)
        self.assertEqual(r["data"]["saveListOption"]["code"], "PENSION_ADMIN")
        self.assertEqual(self.create_entity("PENSION_ADMIN")["data"]["createEntity"]["entityTypeLabel"], "Pension administrator")
        self.gql(save, {"d": {"listName": "ENTITY_TYPE", "code": "PENSION_ADMIN", "label": "Pension administrator",
                              "isActive": False}}, self.token)
        self.assertIn("errors", self.create_entity("PENSION_ADMIN"))
