"""End-to-end smoke test of the main governance flows through GraphQL."""
import json

from django.test import TestCase, override_settings

from apps.accounts.models import User


def gql(client, query, variables=None, token=None):
    headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
    resp = client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                       content_type="application/json", **headers)
    body = resp.json()
    return body


LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken mfaRequired user{ fullName role } } }"


@override_settings(MFA_REQUIRED=False)
class GovernanceFlowTest(TestCase):
    def setUp(self):
        self.sec = User.objects.create_user("sec@example.com", "S3cure-pass-123", first_name="Grace", last_name="Sec", role="COMPANY_SECRETARY")
        self.d1 = User.objects.create_user("d1@example.com", "S3cure-pass-123", first_name="Ann", last_name="One", role="DIRECTOR")
        self.d2 = User.objects.create_user("d2@example.com", "S3cure-pass-123", first_name="Ben", last_name="Two", role="DIRECTOR")
        self.outsider = User.objects.create_user("x@example.com", "S3cure-pass-123", first_name="Out", last_name="Sider", role="DIRECTOR")

    def login(self, email):
        r = gql(self.client, LOGIN, {"e": email, "p": "S3cure-pass-123"})
        self.assertNotIn("errors", r, r)
        return r["data"]["login"]["accessToken"]

    def test_full_flow(self):
        sec = self.login("sec@example.com")
        r = gql(self.client, 'mutation{ createEntity(data:{name:"Acme Re Brokers Ltd", entityType:"REINSURANCE_BROKER", regulator:"IRA"}){ id } }', token=sec)
        entity_id = r["data"]["createEntity"]["id"]
        r = gql(self.client, 'mutation($e:ID!){ createBoard(data:{entityId:$e, name:"Main Board"}){ id } }', {"e": entity_id}, sec)
        board_id = r["data"]["createBoard"]["id"]
        # Appointments are MC3 maker-checker requests (covered in apps.approvals tests); seed the
        # seats directly so this test stays on the meeting flow. The company secretary manages only
        # boards they serve (document 02 "User roles").
        import datetime

        from apps.entities.models import BoardMembership

        for u, pos in ((self.sec, "SECRETARY"), (self.d1, "CHAIR"), (self.d2, "MEMBER")):
            BoardMembership.objects.create(board_id=board_id, user=u, position=pos, start_date=datetime.date(2020, 1, 1))

        r = gql(self.client, '''mutation($b:ID!){ createMeeting(data:{boardId:$b,title:"Q4 Board",
                startsAt:"2030-01-10T09:00:00+03:00", endsAt:"2030-01-10T12:00:00+03:00"}){ id attendance{ user{ email } } } }''',
                {"b": board_id}, sec)
        self.assertNotIn("errors", r, r)
        meeting_id = r["data"]["createMeeting"]["id"]
        self.assertEqual(len(r["data"]["createMeeting"]["attendance"]), 3)  # secretary, chair, member

        # Director cannot see the draft meeting of a board they sit on? (They're chair, so they can.)
        d2 = self.login("d2@example.com")
        r = gql(self.client, "{ meetings{ id } }", token=d2)
        self.assertEqual(r["data"]["meetings"], [])  # draft hidden from ordinary member

        # Outsider cannot open the board
        out = self.login("x@example.com")
        r = gql(self.client, "query($id:ID!){ board(id:$id){ name } }", {"id": board_id}, out)
        self.assertIn("errors", r)

        # Resolution + e-vote
        r = gql(self.client, '''mutation($b:ID!){ createResolution(data:{boardId:$b, reference:"RES/2030/001",
                title:"Approve 2030 reinsurance programme", body:"THAT the Board approves...", category:"REINSURANCE"}){ id } }''',
                {"b": board_id}, sec)
        res_id = r["data"]["createResolution"]["id"]
        d1 = self.login("d1@example.com")
        # MC9: the secretary drafted it, so the chair (another manager) opens voting.
        r = gql(self.client, "mutation($id:ID!){ openVoting(id:$id){ status } }", {"id": res_id}, d1)
        self.assertNotIn("errors", r, r)
        for tok, choice in ((d1, "FOR"), (d2, "FOR")):
            r = gql(self.client, 'mutation($r:ID!,$c:String!){ castVote(resolutionId:$r, choice:$c){ receiptHash } }',
                    {"r": res_id, "c": choice}, tok)
            self.assertNotIn("errors", r, r)
        r = gql(self.client, 'mutation($r:ID!){ castVote(resolutionId:$r, choice:"AGAINST"){ id } }', {"r": res_id}, d2)
        self.assertIn("errors", r)  # double vote rejected
        r = gql(self.client, "mutation($id:ID!){ closeVoting(id:$id){ status tally{ votesFor eligible passed } } }", {"id": res_id}, sec)
        self.assertEqual(r["data"]["closeVoting"]["status"], "PASSED", r)

        r = gql(self.client, "{ dashboardStats{ upcomingMeetings pendingVotes } auditChainStatus{ ok } }", token=sec)
        self.assertNotIn("errors", r, r)
        self.assertTrue(r["data"]["auditChainStatus"]["ok"])

    def test_lockout(self):
        for _ in range(5):
            gql(self.client, LOGIN, {"e": "d1@example.com", "p": "wrong"})
        r = gql(self.client, LOGIN, {"e": "d1@example.com", "p": "S3cure-pass-123"})
        self.assertIn("locked", r["errors"][0]["message"])
