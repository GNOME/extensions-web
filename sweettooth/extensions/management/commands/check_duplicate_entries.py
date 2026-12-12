# SPDX-License-Identifier: AGPL-3.0-or-later

from collections import Counter
from zipfile import BadZipFile, ZipFile

from django.core.management.base import BaseCommand, CommandError

from sweettooth.extensions.models import ExtensionVersion


class Command(BaseCommand):
    help = "List duplicate ZIP member names in stored extension versions of any status."

    def handle(self, *args, **options):
        versions = ExtensionVersion.objects.select_related("extension").order_by("pk")
        unreadable = 0
        for version in versions.iterator():
            prefix = (
                f"[{version.pk}][{version.extension.uuid}: {version.version}]"
                f"[{version.get_status_display()}]"
            )
            try:
                with version.source.open("rb") as source, ZipFile(source) as archive:
                    counts = Counter(archive.namelist())
            except (BadZipFile, OSError, ValueError, NotImplementedError) as exc:
                unreadable += 1
                self.stderr.write(f"{prefix} Unable to read archive: {exc}")
                continue

            for name, count in counts.items():
                if count > 1:
                    self.stdout.write(f"{prefix} {name!r} ({count} entries)")

        if unreadable:
            raise CommandError(f"Unable to check {unreadable} archive(s).")
