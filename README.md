# ModelLists

แค็ตตาล็อกโมเดลแยกตาม Runtime และงาน / Independent model catalog by runtime and task.

- **LocalPython (.lpmodel):** ผ่าน Python worker; แม้น้ำหนักภายในจะเป็น ONNX ก็ยังนับเป็น LocalPython
- **LocalONNX (.onnxmodel):** ใช้ ONNX adapter โดยตรง ไม่ใช่ Python worker
- **STT:** แปลงเสียงเป็นข้อความ / Speech-to-text
- **TTS:** อ่านข้อความเป็นเสียง / Text-to-speech

สถานะ prepared-local หมายถึงมีแพ็กเกจในเครื่องและตรวจสอบ SHA-256 แล้ว ไม่ได้รับรองการทำงานจริงหรือสิทธิ์เชิงพาณิชย์; ดูช่อง Publication สำหรับสถานะ GitHub จริง
สถานะ gated-no-weights หมายถึงยังไม่มีไฟล์น้ำหนักและผู้ใช้ต้องได้รับอนุญาตจากต้นทางก่อน; prepared-local-gated หมายถึงผู้ใช้ได้รับอนุญาตและมีแพ็กเกจที่ตรวจสอบแล้วในเครื่องเท่านั้น ไม่ได้อนุญาตให้เผยแพร่ไฟล์

สถานะ adapter-pending หมายถึงมีข้อมูลต้นทางและแผน adapter แต่ยังติดตั้งหรือใช้งานใน Nori ไม่ได้ ไม่ใช่แพ็กเกจที่ผ่านการทดสอบ (staged-verified หมายถึงไฟล์ต้นทางดาวน์โหลดและตรวจ SHA แล้วเท่านั้น)

ไฟล์ [models.json](models.json) เก็บภาษา รายละเอียดสิทธิ์ ลิงก์ต้นทาง เวอร์ชัน ขนาด และ SHA-256 แบบเต็ม พร้อม commit ของ repo ที่ตรวจสอบไว้

## LocalPython

### STT

| Model | Version | Languages | License / Usage | Status | Publication | Archive size |
| --- | --- | --- | --- | --- | --- | --- |
| Model-STT-Python-WhisperBase ([upstream](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66)) | 1.0.0 | 99 languages incl. Thai | MIT / review-required | prepared-local | not-published | 222.2 MB |
| Model-STT-Python-WhisperLargeV3Turbo ([upstream](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo/tree/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf)) | 1.0.0 | 100 languages incl. Thai | MIT / review-required | prepared-local | not-published | 1,581.2 MB |
| Model-STT-Python-WhisperMedium ([upstream](https://huggingface.co/Systran/faster-whisper-medium/tree/08e178d48790749d25932bbc082711ddcfdfbc4f)) | 1.0.0 | 99 languages incl. Thai | MIT / review-required | prepared-local | not-published | 1,502.4 MB |
| Model-STT-Python-WhisperSmall ([upstream](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120)) | 1.0.0 | 99 languages incl. Thai | MIT / review-required | prepared-local | not-published | 535.3 MB |
| Model-STT-Python-WhisperTiny ([upstream](https://huggingface.co/Systran/faster-whisper-tiny/tree/d90ca5fe260221311c53c58e660288d3deb8d356)) | 1.0.3 | 99 languages incl. Thai | MIT / review-required | prepared-local | not-published | 158.8 MB |

### TTS

| Model | Version | Languages | License / Usage | Status | Publication | Archive size |
| --- | --- | --- | --- | --- | --- | --- |
| Model-TTS-Python-FastThaiG2PThaiSom ([upstream](https://github.com/awslabs/FastThaiG2P/releases/tag/v0.3.0)) | 0.3.0 | th, en | Apache-2.0 / review-required | prepared-local | not-published | 373.5 MB |
| Model-TTS-Python-KokoroMultilingualINT8 ([upstream](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1)) | 1.0.0 | en, es, fr, hi, it, ja, pt | Apache-2.0 / review-required | prepared-local | not-published | 223.6 MB |
| Model-TTS-Python-MakHamParadee ([upstream](https://huggingface.co/pythainlp/MakHamTTS)) | 1.0.0 | th, en | Apache-2.0 / review-required | prepared-local | not-published | 79.2 MB |
| Model-TTS-Python-MeloChineseONNX ([upstream](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models)) | 1.0.0 | zh | MIT / review-required | prepared-local | not-published | 191.1 MB |
| Model-TTS-Python-Supertonic3MultilingualINT8 ([upstream](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models)) | 1.0.0 | 31 languages | OpenRAIL-M / review-required | prepared-local | not-published | 155.6 MB |
| Model-TTS-Python-WayuPaxaEdgeNC ([upstream](https://huggingface.co/wayu-ai/wayu-paxa-tts-edge)) | 1.0.0 | th, en | CC-BY-NC-4.0 / personal-only | prepared-local | not-published | 830.1 MB |

## LocalONNX

### STT

| Model | Version | Languages | License / Usage | Status | Publication | Archive size |
| --- | --- | --- | --- | --- | --- | --- |
| Model-STT-ONNX-PathummaFastConformerRNNTINT8 ([upstream](https://huggingface.co/chanasia/Pathumma-stt-th-fastconformer-rnnt-large-int8/tree/6efbcc3d355a3e1b5170ddcce8843382d51a2ca2)) | 0.1.0-candidate | th | CC-BY-4.0 / review-required | adapter-pending | not-published | — (198.7 MB inputs) |
| [Model-STT-ONNX-PaxaPoopeyASR](https://github.com/funggier/Model-STT-ONNX-PaxaPoopeyASR) ([upstream](https://huggingface.co/paxalabs/paxa-poopeyasr-50m/tree/8663a4bceb31ca0c7993a786dd1ea7fbb418c220)) | 1.0.0 | th, en | CC-BY-SA-4.0 / review-required | prepared-local-gated | [Download](https://github.com/funggier/Model-STT-ONNX-PaxaPoopeyASR/releases/download/v1.0.0/Model-STT-ONNX-PaxaPoopeyASR-v1.0.0.onnxmodel) | 51.4 MB |
| Model-STT-ONNX-TyphoonASRRealtimeINT8 ([upstream](https://huggingface.co/juti-ai/typhoon-asr-realtime-onnx/tree/787f2fc8dc9b1842f0e1d13f4d8ba38c8a220733)) | 0.1.0-candidate | th | CC-BY-4.0 / review-required | adapter-pending | not-published | — (137.8 MB inputs) |
| Model-STT-ONNX-VISAIOpenSpeechFlashINT8 ([upstream](https://huggingface.co/ohmeet-com/visai-openspeech-offline-flash-onnx-int8/tree/fbadff1b28029baf4715a5f79da3aef180d83647)) | 0.1.0-candidate | th, en, zh | CC-BY-SA-4.0 / review-required | adapter-pending | not-published | — (427.6 MB inputs) |
| [Model-STT-ONNX-VISAIOpenSpeechStreamingINT8](https://github.com/funggier/Model-STT-ONNX-VISAIOpenSpeechStreamingINT8) (Live Voice; Nori ≥0.47.30) ([upstream](https://huggingface.co/pythainlp/pythaiasr-visai-openspeech-streaming-flash-preview-onnx/tree/b35abbf0f09cd01d791ca58be16138ba3caad6d6)) | 1.0.0 | th, en, zh | CC-BY-SA-4.0 / commercial-allowed | prepared-local | [Download](https://github.com/funggier/Model-STT-ONNX-VISAIOpenSpeechStreamingINT8/releases/download/v1.0.0/Model-STT-ONNX-VISAIOpenSpeechStreamingINT8-v1.0.0.onnxmodel) | 182.6 MB |

### TTS

| Model | Version | Languages | License / Usage | Status | Publication | Archive size |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | No packages yet | — | — |

## Licensing and contribution

ใบอนุญาตนี้เป็นข้อมูลที่รายงานใน manifest ของโมเดลแต่ละตัว ไม่ใช่การรับรองสิทธิ์ทุกส่วนของแพ็กเกจ: อ่าน LICENSE/NOTICE และแหล่งข้อมูลของ repo นั้นก่อนใช้หรือเผยแพร่
Wayu Paxa Edge: noncommercial only (CC BY-NC 4.0); Supertonic: use-based restrictions (OpenRAIL-M); Kokoro: model Apache-2.0, bundled GPL notices and review hold. Paxa ASR: authorized original gated import, source rights reviewed against CC BY-SA 4.0 and attributed according to original NOTICE. The unchanged package manifest retains its historical review marker. No model weights are included in the catalog repository. Only actual verified public repositories and release assets are linked.

## Nori release link

ModelLists is the single central model-catalog entry point for Nori release notes: https://github.com/funggier/ModelLists. The catalog retains individual verified public links here. All other entries are reference metadata, not downloads.

No model weights are stored in ModelLists and no automatic downloads occur. See [publications.json](publications.json) for public-source and asset review decisions. Local paths in models.json are evidence paths only, not links for public downloads. To add a model, prepare a sibling repository with pinned metadata and license evidence, then regenerate the catalog.

## Refresh / verify

Run from this directory with Python 3.11+:

    python catalog.py --write
    python catalog.py --check --hash

--write regenerates the README and JSON from sibling repo metadata; --check compares the exact catalog to that metadata and current repo commits; --hash additionally streams every available archive to compare its SHA-256. This does not run inference.
