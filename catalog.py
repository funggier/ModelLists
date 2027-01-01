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
def catalog(verify_hash=False):
    result=[]
    for r in sorted(ROOT.glob("Model-*-*")):
        if not r.is_dir() or not (r/".git").exists(): continue
        name=r.name
        kind=name.split("-")[1].lower()
        if kind not in ("stt","tts"):continue
        runtime=name.split("-")[2]
        repo_path="../"+name
        entry={"repository":name,"repository_path":repo_path,"public_repository_url":None,"repository_revision":git(r,"rev-parse","HEAD"),"kind":kind}
        candidate=r/"candidate.json"
        if candidate.is_file():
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
            assert path.suffix==".lpmodel" and path.stat().st_size==rel["original_archive_size_bytes"]
            with zipfile.ZipFile(path) as z:
                assert z.namelist()[0]=="manifest.json" and json.loads(z.read("manifest.json"))==m
            if verify_hash:
                assert sha(path)==rel["original_archive_sha256"],name
                print("SHA256 OK:",name,flush=True)
            rights={**rel["rights"],"usage":rel.get("usage","review-required")}
            entry.update({"provider":"LocalPython","runtime":{"python":m["runtime"]["python"],"platform":m["runtime"]["platform"],"worker_protocol":m["engine"]["protocol"]},"package":m["package"],"upstream":rel["source"],"rights":rights,"review_note":rel.get("review_note"),"status":"prepared-local","archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]},"metadata_path":repo_path+"/release.json"})
        elif runtime=="ONNX" and name!="Model-STT-ONNX-PaxaPoopeyASR":
            rel=read(r/"release.json")
            path=r/"dist"/rel["release_filename"]
            assert rel["provider"]=="LocalONNX" and path.suffix==".onnxmodel" and path.stat().st_size==rel["original_archive_size_bytes"]
            with zipfile.ZipFile(path) as z:
                assert z.namelist()[0]=="manifest.json"
                m=json.loads(z.read("manifest.json"))
                assert m["format"]=="nori.model-package" and m["format_version"]==1 and m["runtime"]["provider"]=="localonnx"
                assert m["package"]["id"]==rel["package_id"] and m["package"]["version"]==rel["version"] and m["package"]["kind"]==kind
                assert m["rights"]==rel["rights"] and m["files"]==rel["payload_manifest"] and len(m["files"])==rel["payload_files"]
            if verify_hash:
                assert sha(path)==rel["original_archive_sha256"],name
                print("SHA256 OK:",name,flush=True)
            entry.update({"provider":"LocalONNX","runtime":m["runtime"],"package":m["package"],"upstream":rel["source"],"rights":rel["rights"],"review_note":rel["review_note"],"status":"prepared-local","installable":True,"inference_tested":rel.get("inference_tested",False),"archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]},"metadata_path":repo_path+"/release.json"})
            if m["runtime"]["adapter"]=="visai-openspeech-ctc-stream-v1":entry["compatibility"]="Nori v0.47.30 or newer; Live Voice, not whole-clip dictation."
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
                assert path.suffix==".onnxmodel" and path.stat().st_size==rel["original_archive_size_bytes"] and rel["rights"]==rights
                with zipfile.ZipFile(path) as z:
                    assert z.namelist()[0]=="manifest.json"
                    m=json.loads(z.read("manifest.json"))
                    assert m["package"]==p and m["runtime"]==rt and m["rights"]==rights and m["files"]==rel["payload_manifest"]
                if verify_hash:
                    assert sha(path)==rel["original_archive_sha256"],name
                    print("SHA256 OK:",name,flush=True)
                entry.update({"status":"prepared-local-gated","review_note":rel["review_note"],"metadata_path":repo_path+"/release.json","archive":{"path":repo_path+"/dist/"+path.name,"sha256":rel["original_archive_sha256"],"size_bytes":rel["original_archive_size_bytes"],"format":m["format"],"format_version":m["format_version"],"payload_files":rel["payload_files"]}})
            else:
                assert not list((r/"dist").glob("*.onnxmodel")),"Gated package requires separate review"
        result.append(entry)
    assert len({e["package"]["id"] for e in result})==len(result),"Duplicate package ID"
    pubs=read(BASE/"publications.json")
    for e in result:
        pub=pubs["models"].get(e["repository"])
        if pub:
            e["public_repository_url"]=pub["repository_url"]
            e["public_release_url"]=pub["release_url"]
            e["public_asset_url"]=pub["asset_url"]
            e["publication_status"]=pub["status"]
            e["publication_review"]=pub["review_note"]
        else:
            e["public_release_url"]=None
            e["public_asset_url"]=None
            e["publication_status"]="not-published"
            e["publication_review"]=next((note for family,note in pubs["hold_by_family"].items() if family.lower() in e["repository"].lower()),"Publication review pending.")
    return {"schema_version":1,"catalog":"ModelLists","publication":{"status":"public-catalog","catalog_public_url":pubs["catalog_public_url"],"nori_release_link":pubs["catalog_public_url"]},"description":"Independent model catalog; public links only for verified published repositories/assets. Local archive paths and SHA values are evidence, not public download links.","models":result}
def md(c):
    lines=["# ModelLists","", "แค็ตตาล็อกโมเดลแยกตาม Runtime และงาน / Independent model catalog by runtime and task.","","- **LocalPython (.lpmodel):** ผ่าน Python worker; แม้น้ำหนักภายในจะเป็น ONNX ก็ยังนับเป็น LocalPython","- **LocalONNX (.onnxmodel):** ใช้ ONNX adapter โดยตรง ไม่ใช่ Python worker","- **STT:** แปลงเสียงเป็นข้อความ / Speech-to-text","- **TTS:** อ่านข้อความเป็นเสียง / Text-to-speech","","สถานะ prepared-local หมายถึงมีแพ็กเกจในเครื่องและตรวจสอบ SHA-256 แล้ว ไม่ได้รับรองการทำงานจริงหรือสิทธิ์เชิงพาณิชย์; ดูช่อง Publication สำหรับสถานะ GitHub จริง","สถานะ gated-no-weights หมายถึงยังไม่มีไฟล์น้ำหนักและผู้ใช้ต้องได้รับอนุญาตจากต้นทางก่อน; prepared-local-gated หมายถึงผู้ใช้ได้รับอนุญาตและมีแพ็กเกจที่ตรวจสอบแล้วในเครื่องเท่านั้น ไม่ได้อนุญาตให้เผยแพร่ไฟล์","","สถานะ adapter-pending หมายถึงมีข้อมูลต้นทางและแผน adapter แต่ยังติดตั้งหรือใช้งานใน Nori ไม่ได้ ไม่ใช่แพ็กเกจที่ผ่านการทดสอบ (staged-verified หมายถึงไฟล์ต้นทางดาวน์โหลดและตรวจ SHA แล้วเท่านั้น)","", "ไฟล์ [models.json](models.json) เก็บภาษา รายละเอียดสิทธิ์ ลิงก์ต้นทาง เวอร์ชัน ขนาด และ SHA-256 แบบเต็ม พร้อม commit ของ repo ที่ตรวจสอบไว้","","## LocalPython"]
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
                if e["public_asset_url"]:publication=f'[Download]({e["public_asset_url"]})'
                if e.get("compatibility"):name += " (Live Voice; Nori ≥0.47.30)"
                lines.append(f'| {name} ([upstream]({e["upstream"]})) | {p["version"]} | {l} | {rights["spdx"]} / {rights["usage"]} | {e["status"]} | {publication} | {size} |')
    lines += ["","## Licensing and contribution","", "ใบอนุญาตนี้เป็นข้อมูลที่รายงานใน manifest ของโมเดลแต่ละตัว ไม่ใช่การรับรองสิทธิ์ทุกส่วนของแพ็กเกจ: อ่าน LICENSE/NOTICE และแหล่งข้อมูลของ repo นั้นก่อนใช้หรือเผยแพร่","Wayu Paxa Edge: noncommercial only (CC BY-NC 4.0); Supertonic: use-based restrictions (OpenRAIL-M); Kokoro: model Apache-2.0, bundled GPL notices and review hold. Paxa ASR: authorized original gated import, source rights reviewed against CC BY-SA 4.0 and attributed according to original NOTICE. The unchanged package manifest retains its historical review marker. No model weights are included in the catalog repository. Only actual verified public repositories and release assets are linked.","","## Nori release link","","ModelLists is the single central model-catalog entry point for Nori release notes: https://github.com/funggier/ModelLists. The catalog retains individual verified public links here. All other entries are reference metadata, not downloads.","","No model weights are stored in ModelLists and no automatic downloads occur. See [publications.json](publications.json) for public-source and asset review decisions. Local paths in models.json are evidence paths only, not links for public downloads. To add a model, prepare a sibling repository with pinned metadata and license evidence, then regenerate the catalog.","","## Refresh / verify","","Run from this directory with Python 3.11+:","","    python catalog.py --write","    python catalog.py --check --hash","","--write regenerates the README and JSON from sibling repo metadata; --check compares the exact catalog to that metadata and current repo commits; --hash additionally streams every available archive to compare its SHA-256. This does not run inference.",""]
    return "\n".join(lines)
def main():
    parser=argparse.ArgumentParser()
    grp=parser.add_mutually_exclusive_group(required=True); grp.add_argument("--write",action="store_true"); grp.add_argument("--check",action="store_true")
    parser.add_argument("--hash",action="store_true")
    a=parser.parse_args()
    c=catalog(a.hash); raw=json.dumps(c,ensure_ascii=False,indent=2)+"\n"; markdown=md(c)
    for p,s in [(BASE/"models.json",raw),(BASE/"README.md",markdown)]:
        if a.write:p.write_text(s,encoding="utf8",newline="\n")
        else:assert p.read_text(encoding="utf8")==s,"Catalog differs: "+p.name
    print("Catalog verified:",len(c["models"]),"entries;",sum(e["archive"] is not None for e in c["models"]),"archives")
if __name__=="__main__":main()
