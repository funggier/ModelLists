"""Check every published catalog entry against GitHub's actual release assets.

Uses authenticated gh CLI only for public release metadata. Never downloads or
re-publishes model binaries. An installable package must match release.json.
"""
from pathlib import Path
import json
import subprocess
from urllib.parse import urlsplit, unquote
from catalog import catalog

def gh_json(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", endpoint], encoding="utf-8"))

def verify(model, pub, release):
    assert release["draft"] is False and release["prerelease"] is False, model["repository"]
    assert release["html_url"]==pub["release_url"], model["repository"]
    url=pub.get("asset_url") or pub.get("builder_asset_url")
    if not url:
        return
    found=[a for a in release["assets"] if a["browser_download_url"]==url]
    assert len(found)==1, model["repository"]
    a=found[0]
    assert a["state"]=="uploaded" and a["size"]>0, model["repository"]
    if pub["status"]=="package-published":
        assert a["digest"]=="sha256:"+model["archive"]["sha256"], model["repository"]
        assert a["size"]==model["archive"]["size_bytes"], model["repository"]
    else:
        assert pub.get("builder_sha256"), "Record exact public builder SHA"
        assert a["digest"]=="sha256:"+pub["builder_sha256"], model["repository"]
        if "builder_size_bytes" in pub:
            assert a["size"]==pub["builder_size_bytes"], model["repository"]

def main():
    cat = catalog()
    pubs=json.loads((Path(__file__).resolve().parent/"publications.json").read_text(encoding="utf-8-sig"))["models"]
    by_name={e["repository"]:e for e in cat["models"]}
    assert set(pubs)<=set(by_name), "Unknown publication entry"
    for name,pub in pubs.items():
        tag=unquote(urlsplit(pub["release_url"]).path.split("/releases/tag/",1)[1])
        assert "/" not in tag, "Invalid tag"
        release=gh_json(f"repos/funggier/{name}/releases/tags/{tag}")
        verify(by_name[name],pub,release)
        repo=gh_json(f"repos/funggier/{name}")
        assert repo["private"] is False, name
        print("REMOTE VERIFIED:",name,tag,pub["status"],flush=True)
    print("Remote verified:",len(pubs),"publications")
if __name__=="__main__":
    main()
