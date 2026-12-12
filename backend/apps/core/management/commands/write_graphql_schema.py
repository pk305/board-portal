"""python manage.py write_graphql_schema [path] - writes SDL used by the frontend's GraphQL Codegen."""
from pathlib import Path

from django.core.management.base import BaseCommand
from strawberry.printer import print_schema


class Command(BaseCommand):
    help = "Export the GraphQL schema (SDL) for frontend code generation."

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", default="schema.graphql")

    def handle(self, *args, path, **options):
        from config.schema import schema

        Path(path).write_text(print_schema(schema) + "\n")
        self.stdout.write(self.style.SUCCESS(f"Schema written to {path}"))
