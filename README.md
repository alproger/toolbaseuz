# ToolBase.uz

[Live website](https://toolbase.uz/) · [Uzbek homepage](index.html) · [Russian homepage](ru/index.html) · [English homepage](en/index.html)

ToolBase provides web tools for working with documents, images and text. This repository contains an earlier static frontend. The deployed service has evolved independently, so the current website and this checkout can differ.

## Explore the code

| Feature | Implementation |
| --- | --- |
| Uzbek Latin ↔ Cyrillic conversion | [Transliteration rules](tools/lotin-krill/js/translit.js) and [word exceptions](tools/lotin-krill/js/exceptions.js) handle digraphs, case and apostrophe variants. |
| Document conversion | [DOCX transliteration](tools/doc-lotin-krill/js/doc-translit.js) applies script conversion to documents. |
| Uzbek spelling | [Spelling checker](tools/imlo-tekshirish/js/checker.js) and [interface](tools/imlo-tekshirish/js/ui.js) separate text checks from page interactions. |
| Document templates | [Application form](hujjatlar/ariza/index.html) and [shared document generator](hujjatlar/_shared/hujjat-gen.js) support form-based document creation. |
| File utilities | See the [image compressor](tools/image-compress/js/image-compress.js) and [PDF merger](tools/pdf-merge/js/pdf-merge.js). |

## Run locally

From a terminal with Python 3 installed, serve the repository root over HTTP.

```bash
git clone https://github.com/alproger/toolbaseuz.git
cd toolbaseuz
python -m http.server 8000 --bind 127.0.0.1
```

Open [the local homepage](http://127.0.0.1:8000/) or [the transliterator](http://127.0.0.1:8000/tools/lotin-krill/). Some features may require network access. Use sample files for testing.

## Structure

- [tools/](tools/) contains individual utility pages and scripts.
- [hujjatlar/](hujjatlar/) contains Uzbek document templates.
- [en/](en/) and [ru/](ru/) contain localized pages.
- [Shared styles](assets/css/styles.css), [service worker](sw.js) and [web app manifest](manifest.json) support the site shell.

## O‘zbekcha

[ToolBase.uz](https://toolbase.uz/) hujjatlar, rasmlar va matnlar bilan ishlashga mo‘ljallangan onlayn vositalarni birlashtiradi. Ushbu repozitoriyda saytning avvalgi statik versiyasi saqlangan. Unda lotin va kirill yozuvlari o‘rtasida matn o‘girish, imloni tekshirish va hujjat tayyorlash vositalari bor.

Loyihani kompyuterda sinash uchun yuqoridagi buyruqlarni bajaring va brauzerda [bosh sahifani](http://127.0.0.1:8000/) oching. Yangi vosita qo‘shish tartibi [yo‘riqnomada](QOSHISH-YORIQNOMA.md) berilgan.
