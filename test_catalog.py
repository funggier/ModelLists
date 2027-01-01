import unittest, tempfile, json, zipfile, hashlib
from pathlib import Path
from catalog import apply_publication, md, archive_manifest, compatibility_text

NAME = "Model-STT-Python-Sample"
URL = "https://github.com/funggier/" + NAME
TAG = URL + "/releases/tag/v1.0.0"
ASSET = URL + "/releases/download/v1.0.0/Sample.lpmodel"

def entry():
    return {"repository": NAME, "archive": {"sha256": "a"*64, "size_bytes": 10, "path": "../"+NAME+"/dist/Sample.lpmodel"}}

class PublicationTests(unittest.TestCase):
    def test_direct_asset_requires_exact_local_digest(self):
        with self.assertRaises(AssertionError):
            apply_publication(entry(), {"repository_url":URL,"status":"package-published","release_url":TAG,"asset_url":ASSET,"sha256":"b"*64,"review_note":"verified"}, {})
    def test_builder_is_not_an_installable_download(self):
        e=entry()
        apply_publication(e, {"repository_url":URL,"status":"builder-published","release_url":TAG,"asset_url":None,"builder_asset_url":URL+"/releases/download/v1.0.0/Build.zip","review_note":"local tested, upstream builder only"}, {})
        self.assertIsNone(e["public_asset_url"])
        self.assertEqual(e["public_builder_asset_url"],URL+"/releases/download/v1.0.0/Build.zip")
        self.assertEqual(e["publication_status"],"builder-published")
    def test_verified_installable_link_retains_exact_digest(self):
        e=entry()
        apply_publication(e, {"repository_url":URL,"status":"package-published","release_url":TAG,"asset_url":ASSET,"sha256":"a"*64,"review_note":"verified"}, {})
        self.assertEqual(e["public_asset_url"],ASSET)
        self.assertEqual(e["public_asset_sha256"],"a"*64)
        self.assertEqual(e["status"],"published-installable")
    def test_unpublished_candidate_does_not_get_a_download(self):
        e=entry()
        apply_publication(e, None, {"Sample":"review pending"})
        self.assertIsNone(e["public_asset_url"])
        self.assertEqual(e["publication_review"],"review pending")
    def test_builder_direct_asset_is_rejected(self):
        with self.assertRaises(AssertionError):
            apply_publication(entry(), {"repository_url":URL,"status":"builder-published","release_url":TAG,"asset_url":ASSET,"review_note":"invalid"}, {})
class CompatibilityTests(unittest.TestCase):
    def test_pending_compatible_nori_release_is_not_claimed_available(self):
        self.assertEqual(compatibility_text({"minimum_nori":"0.47.31","status":"pending-compatible-Nori-release"}),"Requires Nori v0.47.31 (release pending).")
    def test_string_retains_existing_compatibility(self):
        self.assertEqual(compatibility_text("Nori v0.47.30 or newer."),"Nori v0.47.30 or newer.")

class ArchiveRetentionTests(unittest.TestCase):
    def test_missing_public_archive_uses_exact_verified_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Sample.lpmodel"
            m={"format":"test","package":{"id":"sample"}}
            rel={"original_archive_sha256":"a"*64,"original_archive_size_bytes":10,"release_filename":p.name}
            pub={"status":"package-published","sha256":"a"*64,"asset_url":ASSET}
            cached={"sha256":"a"*64,"size_bytes":10,"manifest":m}
            self.assertEqual(archive_manifest(p,rel,pub,cached,True),(m,False))
    def test_missing_unpublished_or_builder_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Sample.lpmodel"
            rel={"original_archive_sha256":"a"*64,"original_archive_size_bytes":10}
            cached={"sha256":"a"*64,"size_bytes":10,"manifest":{}}
            for pub in (None,{"status":"builder-published","sha256":"a"*64}):
                with self.assertRaises(AssertionError): archive_manifest(p,rel,pub,cached,True)
    def test_missing_archive_rejects_mismatched_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Sample.lpmodel"
            rel={"original_archive_sha256":"a"*64,"original_archive_size_bytes":10}
            pub={"status":"package-published","sha256":"a"*64,"asset_url":ASSET}
            with self.assertRaises(AssertionError): archive_manifest(p,rel,pub,{"sha256":"b"*64,"size_bytes":10,"manifest":{}},True)
    def test_present_archive_still_checks_exact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Sample.lpmodel"
            m={"format":"test"}
            with zipfile.ZipFile(p,"w") as z: z.writestr("manifest.json",json.dumps(m))
            rel={"original_archive_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"original_archive_size_bytes":p.stat().st_size}
            self.assertEqual(archive_manifest(p,rel,None,None,True),(m,True))
            rel["original_archive_sha256"]="b"*64
            with self.assertRaises(AssertionError): archive_manifest(p,rel,None,None,True)

if __name__ == "__main__":
    unittest.main()
