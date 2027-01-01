from pathlib import Path
import ast, hashlib, json, subprocess, zipfile, sys, argparse

BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def git(r,*args):
    return subprocess.check_output(["git","-C",str(r),*args],text=True).strip()
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def archive_manifest(path, rel, publication, cached, verify_hash=False):
    """Use archive bytes when present; otherwise require exact prior public-package evidence."""
    digest=rel["original_archive_sha256"]
    size=rel["original_archive_size_bytes"]
    if path.is_file():
        assert path.stat().st_size==size, "Archive size mismatch"
        with zipfile.ZipFile(path) as z:
            assert z.namelist()[0]=="manifest.json"
            manifest=json.loads(z.read("manifest.json"))
        if verify_hash:
            assert sha(path)==digest, "Archive SHA mismatch"
        if cached:
            assert cached["sha256"]==digest and cached["size_bytes"]==size and cached["manifest"]==manifest, "Retained public manifest differs"
        return manifest,True
    assert publication and publication.get("status")=="package-published" and publication.get("asset_url") and publication.get("sha256")==digest, "Missing local archive without equivalent public package"
    assert cached and cached["sha256"]==digest and cached["size_bytes"]==size, "Missing or mismatched retained manifest"
    assert isinstance(cached["manifest"],dict), "Invalid retained manifest"
    return cached["manifest"],False

def compatibility_text(value):
    if isinstance(value,str): return value
    assert isinstance(value,dict) and value.get("minimum_nori"), "Invalid model compatibility"
    minimum=value["minimum_nori"]
    if value.get("status")=="pending-compatible-Nori-release":
        return "Requires Nori v"+minimum+" (release pending)."
    return "Requires Nori v"+minimum+" or newer."

def apply_publication(e,pub,holds):
    """Bind public links to the actual artifact kind and exact local package digest."""
    e["public_repository_url"]=None
    e["public_release_url"]=None
    e["public_asset_url"]=None
    e["public_builder_asset_url"]=None
    e["public_asset_sha256"]=None
    e["publication_status"]="not-published"
    e["publication_review"]=next((note for family,note in holds.items() if family.lower() in e["repository"].lower()),"Publication review pending.")
    if not pub:
        return
    expected_repo="https://github.com/funggier/"+e["repository"]
    assert pub["repository_url"]==expected_repo, "Unexpected publication repository"
    assert pub["release_url"].startswith(expected_repo+"/releases/tag/"), "Invalid release URL"
    status=pub["status"]
    assert status in ("package-published","builder-published","source-published")
    direct=pub.get("asset_url")
    builder=pub.get("builder_asset_url")
    if status=="package-published":
        archive=e["archive"]
        assert archive and direct and not builder, "Installable release requires its own verified package"
        assert direct.startswith(expected_repo+"/releases/download/") and direct.endswith("/"+Path(archive["path"]).name), "Invalid direct package link"
        assert pub["sha256"]==archive["sha256"], "Published package SHA differs from local inspected archive"
        e["public_asset_sha256"]=pub["sha256"]
        e["status"]="published-installable"
        e["installable"]=True
    else:
        assert not direct, "Source/builder release cannot advertise a direct installable package"
        if builder: assert builder.startswith(expected_repo+"/releases/download/"), "Invalid builder link"
    e.update({"public_repository_url":expected_repo,"public_release_url":pub["release_url"],"public_asset_url":direct,"public_builder_asset_url":builder,"publication_status":status,"publication_review":pub["review_note"]})
    if "inference_tested" in pub: e["inference_tested"]=bool(pub["inference_tested"])
    if pub.get("qualification"): e["qualification"]=pub["qualification"]
    if pub.get("compatibility"): e["compatibility"]=compatibility_text(pub["compatibility"])

def catalog(verify_hash=False, capture_public=False):
    result=[]
    pubs=read(BASE/"publications.json")
    cache_path=BASE/"published_manifests.json"
    cache=read(cache_path) if cache_path.is_file() else {}
    def inspect(r,path,rel):
        pub=pubs["models"].get(r.name)
        m,present=archive_manifest(path,rel,pub,cache.get(r.name),verify_hash)
        if present and verify_hash: print("SHA256 OK:",r.name,flush=True)
        if not present: print("RETAINED PUBLIC MANIFEST (local archive absent):",r.name,flush=True)
        if capture_public and present and pub and pub["status"]=="package-published":
            assert verify_hash and pub["sha256"]==rel["original_archive_sha256"]
            cache[r.name]={"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"manifest":m}
        return m,present
    for r in sorted(ROOT.glob("Model-*-*")):
        if not r.is_dir() or not (r/".git").exists(): continue
        name=r.name
        kind=name.split("-")[1].lower()
        if kind not in ("stt","tts"):continue
        runtime=name.split("-")[2]
        repo_path="../"+name
        entry={"repository":name,"repository_path":repo_path,"public_repository_url":None,"repository_revision":git(r,"rev-parse","HEAD"),"kind":kind}
        candidate=r/"candidate.json"
        if candidate.is_file() and not (r/"release.json").is_file():
            c=read(candidate)
            assert c["provider"]=="LocalONNX" and c["package"]["kind"]==kind
            assert c["status"]=="adapter-pending" and c["installable"] is False and c["inference_tested"] is False
            assert c["expected_input_size_bytes"]==sum(a["size_bytes"] for a in c["assets"])
            for s in c["sources"]:
                b=(r/s["card_path"]).read_bytes()
                assert hashlib.sha256(b).hexdigest()==s["card_sha256"]
                assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==s["card_git_blob_oid"]
            if c["artifact_status"]=="staged-verified":
                v=read(r/"evidence"/"asset-verification.json")
                assert v["source_inputs_verified"] and not v["installable"] and not v["inference_tested"]
                assert len(v["assets"])==len(c["assets"])
                vby={a["path"]:a for a in v["assets"]}
                for a in c["assets"]:
                    b=vby[a["path"]]
                    assert a["size_bytes"]==b["size_bytes"] and a["git_blob_oid"]==b["git_blob_oid"] and a["verified_sha256"]==b["sha256"]
                lic=c["license_text_reference"]
                assert hashlib.sha256((r/lic["path"]).read_bytes()).hexdigest()==lic["sha256"]
            entry.update({"provider":"LocalONNX","runtime":{"proposed_adapter":c["proposed_adapter"],"mode":c["mode"],"note":c["runtime_note"]},"package":c["package"],"upstream":c["sources"][0]["url"],"rights":c["rights"],"review_note":c["review_note"],"status":c["status"],"artifact_status":c["artifact_status"],"installable":False,"expected_input_size_bytes":c["expected_input_size_bytes"],"archive":None,"metadata_path":repo_path+"/candidate.json"})
        elif runtime=="Python":
            rel=read(r/"release.json"); m=read(r/"manifest.json")
            assert rel["provider"]=="LocalPython" and m["package"]["id"]==rel["package_id"] and m["package"]["version"]==rel["version"] and m["package"]["kind"]==kind
            assert m["rights"]==rel["rights"]
            path=r/"dist"/rel["release_filename"]
            assert path.suffix==".lpmodel"
            archived,present=inspect(r,path,rel)
            assert archived==m
            rights={**rel["rights"],"usage":rel.get("usage","review-required")}
            if "inference_tested" in rel: entry["inference_tested"]=bool(rel["inference_tested"])
            entry.update({"provider":"LocalPython","runtime":{"python":m["runtime"]["python"],"platform":m["runtime"]["platform"],"worker_protocol":m["engine"]["protocol"]},"package":m["package"],"upstream":rel["source"],"rights":rights,"review_note":rel.get("review_note"),"status":"prepared-local","archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]},"metadata_path":repo_path+"/release.json"})
        elif runtime=="ONNX" and name!="Model-STT-ONNX-PaxaPoopeyASR":
            rel=read(r/"release.json")
            path=r/"dist"/rel["release_filename"]
            assert rel["provider"]=="LocalONNX" and path.suffix==".onnxmodel"
            m,present=inspect(r,path,rel)
            assert m["format"]=="nori.model-package" and m["format_version"]==1 and m["runtime"]["provider"]=="localonnx"
            assert m["package"]["id"]==rel["package_id"] and m["package"]["version"]==rel["version"] and m["package"]["kind"]==kind
            assert m["rights"]==rel["rights"] and m["files"]==rel["payload_manifest"] and len(m["files"])==rel["payload_files"]
            entry.update({"provider":"LocalONNX","runtime":m["runtime"],"package":m["package"],"upstream":rel["source"],"rights":rel["rights"],"review_note":rel["review_note"],"status":"prepared-local","installable":True,"inference_tested":rel.get("inference_tested",False),"archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]},"metadata_path":repo_path+"/release.json"})
            if rel.get("compatibility"):entry["compatibility"]=compatibility_text(rel["compatibility"])
            elif m["runtime"]["adapter"]=="visai-openspeech-ctc-stream-v1":entry["compatibility"]="Nori v0.47.30 or newer; Live Voice, not whole-clip dictation."
        else:
            assert name=="Model-STT-ONNX-PaxaPoopeyASR"
            literals={}
            for node in ast.parse((r/"package.py").read_text(encoding="utf-8")).body:
                if isinstance(node,ast.Assign):
                    for tgt in node.targets:
                        if isinstance(tgt,ast.Name) and tgt.id in ("PKG","RUNTIME","RIGHTS"):
                            literals[tgt.id]=ast.literal_eval(node.value)
            p,rt,rights=(literals[k] for k in ("PKG","RUNTIME","RIGHTS"))
            assert rt["provider"]=="localonnx" and p["kind"]==kind
            release=r/"release.json"
            entry.update({"provider":"LocalONNX","runtime":rt,"package":p,"upstream":rights["source"],"adapter_reference":"https://github.com/paxalabs/paxa-poopeyasr","rights":rights,"review_note":"Gated model; authorized user import only. No packaged weights and no inference validation.","status":"gated-no-weights","archive":None,"metadata_path":repo_path+"/package.py"})
            if release.is_file():
                rel=read(release)
                path=r/"dist"/rel["release_filename"]
                assert rel["provider"]=="LocalONNX" and rel["package_id"]==p["id"] and rel["version"]==p["version"]
                assert path.suffix==".onnxmodel" and rel["rights"]==rights
                m,present=inspect(r,path,rel)
                assert m["package"]==p and m["runtime"]==rt and m["rights"]==rights and m["files"]==rel["payload_manifest"]
                entry.update({"status":"prepared-local-gated","review_note":rel["review_note"],"metadata_path":repo_path+"/release.json","archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]}})
            else:
                assert not list((r/"dist").glob("*.onnxmodel")),"Gated package requires separate review"
        if entry["archive"]:
            entry["archive"]["local_present"]=present
            if not present: entry["status"]="verified-public-package"
        result.append(entry)
    assert len({e["package"]["id"] for e in result})==len(result),"Duplicate package ID"
    if capture_public: cache_path.write_text(json.dumps(cache,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    for e in result:
        apply_publication(e,pubs["models"].get(e["repository"]),pubs["hold_by_family"])
    return {"schema_version":1,"catalog":"ModelLists","publication":{"status":"public-catalog","catalog_public_url":pubs["catalog_public_url"],"nori_release_link":pubs["catalog_public_url"]},"description":"Independent model catalog; public links only for verified published repositories/assets. Local archive paths and SHA values are evidence, not public download links.","models":result}
def md(c):
    lines=["# ModelLists","", "แค็ตตาล็อกโมเดลแยกตาม Runtime และงาน / Independent model catalog by runtime and task.","","- **LocalPython (.lpmodel):** ผ่าน Python worker; แม้น้ำหนักภายในจะเป็น ONNX ก็ยังนับเป็น LocalPython","- **LocalONNX (.onnxmodel):** ใช้ ONNX adapter โดยตรง ไม่ใช่ Python worker","- **STT:** แปลงเสียงเป็นข้อความ / Speech-to-text","- **TTS:** อ่านข้อความเป็นเสียง / Text-to-speech","","สถานะ published-installable หมายถึงมีแพ็กเกจติดตั้งได้ที่เผยแพร่จริงและตรวจสอบ SHA-256 แล้ว; prepared-local หมายถึงมีแพ็กเกจในเครื่องเท่านั้น ดู inference_tested และ qualification ใน models.json สำหรับการทดสอบจริง และช่อง Publication สำหรับสถานะ GitHub","สถานะ gated-no-weights หมายถึงยังไม่มีไฟล์น้ำหนักและผู้ใช้ต้องได้รับอนุญาตจากต้นทางก่อน; prepared-local-gated หมายถึงผู้ใช้ได้รับอนุญาตและมีแพ็กเกจที่ตรวจสอบแล้วในเครื่องเท่านั้น ไม่ได้อนุญาตให้เผยแพร่ไฟล์","","สถานะ adapter-pending หมายถึงมีข้อมูลต้นทางและแผน adapter แต่ยังติดตั้งหรือใช้งานใน Nori ไม่ได้ ไม่ใช่แพ็กเกจที่ผ่านการทดสอบ (staged-verified หมายถึงไฟล์ต้นทางดาวน์โหลดและตรวจ SHA แล้วเท่านั้น)","", "ไฟล์ [models.json](models.json) เก็บภาษา รายละเอียดสิทธิ์ ลิงก์ต้นทาง เวอร์ชัน ขนาด และ SHA-256 แบบเต็ม พร้อม commit ของ repo ที่ตรวจสอบไว้","","## LocalPython"]
    for provider in ("LocalPython","LocalONNX"):
        if provider=="LocalONNX":lines+=["","## LocalONNX"]
        for kind in ("stt","tts"):
            lines+=["","### "+kind.upper(),"","| Model | Version | Languages | License / Usage | Status | Publication | Archive size |","| --- | --- | --- | --- | --- | --- | --- |"]
            matches=[e for e in c["models"] if e["provider"]==provider and e["kind"]==kind]
            if not matches:lines+=["| — | — | — | — | No packages yet | — | — |"]
            for e in matches:
                p=e["package"]; a=e["archive"]; rights=e["rights"]; langs=p["languages"]
                l=", ".join(langs) if len(langs)<8 else f"{len(langs)} languages" + (" incl. Thai" if "th" in langs else "")
                size=f'{a["size_bytes"]/1_000_000:,.1f} MB' if a else (f'— ({e["expected_input_size_bytes"]/1_000_000:,.1f} MB inputs)' if "expected_input_size_bytes" in e else "—")
                name=e["repository"]
                if e["public_repository_url"]:name=f'[{name}]({e["public_repository_url"]})'
                publication=e["publication_status"]
                if e["public_asset_url"]:publication=f'[Download package]({e["public_asset_url"]})'
                elif e["public_builder_asset_url"]:publication=f'[Build locally]({e["public_builder_asset_url"]})'
                elif e["public_release_url"]:publication=f'[Source / instructions]({e["public_release_url"]})'
                if e.get("compatibility"):name += " ("+e["compatibility"]+")"
                lines.append(f'| {name} ([upstream]({e["upstream"]})) | {p["version"]} | {l} | {rights["spdx"]} / {rights["usage"]} | {e["status"]} | {publication} | {size} |')
    lines += ["","## Licensing and contribution","", "ใบอนุญาตนี้เป็นข้อมูลที่รายงานใน manifest ของโมเดลแต่ละตัว ไม่ใช่การรับรองสิทธิ์ทุกส่วนของแพ็กเกจ: อ่าน LICENSE/NOTICE และแหล่งข้อมูลของ repo นั้นก่อนใช้หรือเผยแพร่","Wayu Paxa Edge: noncommercial only (CC BY-NC 4.0); Supertonic: use-based restrictions (OpenRAIL-M); Kokoro: model Apache-2.0, software and native binary redistribution requirements assessed independently. Paxa ASR: authorized original gated import, source rights reviewed against CC BY-SA 4.0 and attributed according to original NOTICE. The unchanged package manifest retains its historical review marker. No model weights are included in the catalog repository. Only actual verified public repositories and release assets are linked. Download package means a directly installable package. Build locally means a source builder that assembles a package from independently obtained exact upstream inputs; some require manual acquisition or a previously authorized original archive (see each release). No model weights or binary runtime dependencies are included in a source-builder release. Source / instructions means no directly downloadable installation package.","","## Nori release link","","ModelLists is the single central model-catalog entry point for Nori release notes: https://github.com/funggier/ModelLists. The catalog retains individual verified public links here. All other entries are reference metadata, not downloads.","","No model weights are stored in ModelLists and no automatic downloads occur. See [publications.json](publications.json) for public-source and asset review decisions. Local paths in models.json are evidence paths only, not links for public downloads. To add a model, prepare a sibling repository with pinned metadata and license evidence, then regenerate the catalog.","","## Refresh / verify","","Run from this directory with Python 3.11+:","","    python catalog.py --write","    python catalog.py --check --hash","","--write regenerates the README and JSON from sibling repo metadata; --check compares the exact catalog to that metadata and current repo commits; --hash additionally streams every available archive to compare its SHA-256. For a removed local archive, only an exact recorded public-package digest and retained manifest are accepted; run python verify_publications.py to independently verify the current public release asset. This does not run inference.",""]
    return "\n".join(lines)
def main():
    parser=argparse.ArgumentParser()
    grp=parser.add_mutually_exclusive_group(required=True); grp.add_argument("--write",action="store_true"); grp.add_argument("--check",action="store_true")
    parser.add_argument("--hash",action="store_true")
    a=parser.parse_args()
    c=catalog(a.hash,capture_public=a.write and a.hash); raw=json.dumps(c,ensure_ascii=False,indent=2)+"\n"; markdown=md(c)
    for p,s in [(BASE/"models.json",raw),(BASE/"README.md",markdown)]:
        if a.write:p.write_text(s,encoding="utf8",newline="\n")
        else:assert p.read_text(encoding="utf8")==s,"Catalog differs: "+p.name
    print("Catalog verified:",len(c["models"]),"entries;",sum(e["archive"] is not None for e in c["models"]),"archives")
if __name__=="__main__":main()
