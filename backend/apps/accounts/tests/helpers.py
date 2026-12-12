import json

from django.test import TestCase, override_settings

from apps.accounts.models import User

PW = "S3cure-pass-123"

LOGIN = """mutation($e:String!,$p:String!){ login(email:$e,password:$p){
  accessToken refreshToken mfaRequired mfaEnrolmentRequired mfaToken passwordChangeRequired passwordChangeToken } }"""
REFRESH = "mutation($t:String!){ refreshToken(refreshToken:$t){ accessToken refreshToken } }"


@override_settings(MFA_REQUIRED=False)
class GqlTestCase(TestCase):
    def gql(self, query, variables=None, token=None, **headers):
        if token:
            headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json", **headers).json()

    def make_user(self, email, role="DIRECTOR", **extra):
        return User.objects.create_user(email, PW, first_name=email[:3], last_name="Test", role=role, **extra)

    def login_raw(self, email, password=PW):
        return self.gql(LOGIN, {"e": email, "p": password})

    def login(self, email, password=PW):
        r = self.login_raw(email, password)
        self.assertNotIn("errors", r, r)
        return r["data"]["login"]
