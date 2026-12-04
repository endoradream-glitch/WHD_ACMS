# Wahid Bangla Voice

Live: https://wahid-bangla-voice.ample.run (hosted on Ample, deployed from this branch)

Voices in the app:
* **Free · Meta MMS Bangla** (default, no key): `facebook/mms-tts-ben` run on CPU
  through ONNX (`naklitechie/mms-tts-bn-ONNX`). CC-BY-NC 4.0, so personal and
  hobby use only. Plain, slightly robotic reading.
* **Google Cloud Chirp 3 HD** (best free daily allowance): 1,000,000 free characters a
  month, about 50 minutes of Bangla a day, then $30 per million. WaveNet/Standard
  get 4,000,000 free characters a month. Both are on
  [Google's price list](https://cloud.google.com/text-to-speech/pricing). Needs a Google
  Cloud project with billing switched on (nothing is charged inside the free allowance;
  set a budget alert). Kolkata (bn-IN) accent. Get a key: Cloud console → enable
  "Cloud Text-to-Speech API" → APIs & Services → Credentials → Create API key → restrict
  it to that API. Save it through the start-up pop-up.
* **Gemini** (paste a Google AI Studio key in the page): the most natural option.
  In Riverborn's Oct–Nov 2026 listener test of hosted Bangla TTS
  ([dataset](https://huggingface.co/datasets/riverborn/bangla-tts-benchmark-results)),
  `gemini-3.8-flash-tts` scored 4.51/5, behind ElevenLabs v4 (4.71) and far
  ahead of Azure Nabanita (2.77).
* Google Cloud and Azure voices also work with their keys.

A small web app that turns Bangla copy into a professional, Bangladeshi-style
voice-over MP3:

1. **Normalize** the text into a *pronunciation script* (numbers, money, dates,
   phone numbers, abbreviations and punctuation spelled out the way a Dhaka
   newsreader would say them).
2. **Edit** the script in the browser if anything should be said differently.
3. **Synthesize** it with Gemini TTS (recommended), Google Cloud TTS or Azure.
4. **Master** it: chunks are joined with even pauses, high-passed and loudness
   normalized to -16 LUFS (YouTube/podcast level), exported as 192 kbps MP3.

## Run it

```bash
cd bangla-voiceover
pip install -r requirements-dev.txt      # also needs ffmpeg on PATH
cp .env.example .env                      # add at least GEMINI_API_KEY
export $(grep -v '^#' .env | xargs)
uvicorn app.main:app --reload             # open http://localhost:8000
```

Compare every voice you have keys for:

```bash
python -m scripts.make_samples            # writes samples/*.mp3
```

Tests: `python -m pytest -q`

Deploy: the `Dockerfile` runs anywhere that runs containers (Render's free web
service via `render.yaml`, Fly.io, Cloud Run). The page at `/` is served by the
same app, so no separate frontend host is needed.

## Which voice engine (checked 4 Dec 2026 against the vendors' own pages)

| Engine | Bangla accent | Price | Free allowance | Commercial use |
|---|---|---|---|---|
| **Gemini 3.8 Flash TTS** (Gemini API, `gemini-3.8-flash-tts`) | "Bangla" listed; Bangladeshi delivery steered with a style prompt | Cloud price list: $0.50 / 1M text tokens in, $9 / 1M audio tokens out until 31 Dec 2026, then $1 / $18 (25 audio tokens per second, so about $0.014 per minute of audio now) | Not confirmed for 3.8. The Gemini API price page shows a free tier for 3.1 Flash TTS Preview | Paid Google API |
| Gemini-TTS in Cloud TTS (`gemini-2.5-pro-tts` etc.) | **bn-BD listed as GA** | 2.5 Flash TTS: $0.50 in / $10 out per 1M tokens | None for Gemini-TTS | Paid Google API |
| Google Cloud TTS Chirp 3: HD | bn-IN only (Kolkata accent), 30 voices | $30 / 1M chars | First 1M chars/month free | Yes |
| Google Cloud TTS WaveNet / Standard | bn-IN only, 4 voices each | $4 / 1M chars | First 4M chars/month free | Yes |
| Azure AI Speech neural | bn-BD Nabanita (F), Pradeep (M) | Price did not render on Azure's page | F0: 0.5M chars/month | Use a paid S0 resource for client work |
| ElevenLabs | Bengali listed (v3/v4 models) | Starter $6/month, 30k credits | 10k credits, no commercial licence | Starter and up |
| ai4bharat/indic-parler-tts | Bengali, Indian-trained | Self-host GPU | — | Apache 2.0 (gated download) |
| Banglabox/chatterbox-bangla-tts | bn-BD | Self-host GPU | — | MIT, but 2 likes and no independent review |
| facebook/mms-tts-ben | Bengali | — | — | **No**: CC-BY-NC 4.0 |
| ehzawad/indicf5-bangla-tts | bn-BD | — | — | **No**: tagged research-only, non-commercial |

Sources: [Cloud TTS pricing](https://cloud.google.com/text-to-speech/pricing),
[Cloud voice list](https://docs.cloud.google.com/text-to-speech/docs/list-voices-and-types),
[Gemini-TTS in Cloud](https://docs.cloud.google.com/text-to-speech/docs/gemini-tts),
[Gemini API speech generation](https://ai.google.dev/gemini-api/docs/speech-generation),
[Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing),
[Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/),
[ElevenLabs pricing](https://elevenlabs.io/pricing), and the Hugging Face model cards.

**Recommendation.** Gemini 3.8 Flash TTS is the only engine here that does
Bangladeshi Bangla with directable, human-sounding delivery ("warm documentary
narrator", "energetic ad read"). At the current price it costs about 1.4 US cents per minute of audio, so a
10-minute voice-over is under $0.20. Use Azure Nabanita/Pradeep as the
"classic newsreader" bn-BD option, and Google Chirp 3 HD only if a Kolkata
accent is acceptable.

Claims from the original research doc that could **not** be confirmed and are
not relied on: Gemini free-tier limits of "3 RPM / 10 RPD", the Fello AI
commercial-use review, BanglaBox's MOS scores, and the Piper `bn_BD` voice
(the Piper voices repo lists no Bengali).

## Pronunciation rules (app/normalizer.py)

* Unicode NFC, zero-width characters removed, `|` and `.` after Bangla become `।`
* Numbers in Bangla or Latin digits → words with হাজার / লাখ / কোটি; comma groups
  (`১,২৫,০০০`, `125,000`) and decimals (`৬.৫` → ছয় দশমিক পাঁচ)
* Years: `১৯৭১ সালে` → উনিশশো একাত্তর সালে, `২০২৫` → দুই হাজার পঁচিশ
* Dates `১৬/১২/১৯৭১`, times `১০:৩০টায়`, `১লা`, `২১শে`, `১ম`, `২১তম`, ranges `১০-১২`
* Money `৳৫০০`, `৫০০ টাকা`, `Tk. 1,200`, `২৫০/-`, `৳১২.৫০` (পয়সা), `$`, `€`, `£`, `₹`
* Percent `২৫%` → পঁচিশ শতাংশ; units `৫ km`
* Phone numbers digit by digit: BD mobiles (with or without +880), hotlines after
  হটলাইন / হেল্পলাইন / নম্বর, any number with a leading zero
* Abbreviations: ডা., মোঃ, মোসাঃ, ড., বি.দ্র., কি.মি., খ্রি., initials like এ.কে.এম.
* URLs and emails are left intact; English words are flagged so you can add
  Bangla spellings through the `lexicon` field (`{"Facebook": "ফেসবুক"}`)
