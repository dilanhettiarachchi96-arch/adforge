# AdForge

Multi-client video ads production pipeline for service work.

Input → `clients/<client>/brand.yaml` + `clients/<client>/assets/`
Output → `clients/<client>/outputs/vN/`

## Pipeline stages

1. Brief → script
2. Voiceover
3. Visuals
4. Motion graphics
5. Subtitles
6. Music and SFX
7. Render

## Step 0 quick start

```bash
bash install_mac.sh
source .venv/bin/activate
python tools/make_mock_clients.py
python make_ad.py --client clothing_demo --stage validate
python make_ad.py --client clothing_demo --length 30
```

Step 0 does not render videos. It creates the service foundation, mock clients,
validation, manifest, cost report, and API-key inventory.

## Add a new client

```bash
cp -R clients/_template clients/my_new_client
# edit:   clients/my_new_client/brand.yaml
# add:    clients/my_new_client/assets/logo.png, assets/product_1.png, ...
python make_ad.py --client my_new_client --stage validate
```

## API keys (optional — stub mode needs none)

Real generation stages read keys from `.env` (see `.env.example`):
`ANTHROPIC_API_KEY` / `OPENAI_API_KEY` (script stage),
`AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION` (voiceover),
`ELEVENLABS_API_KEY` (premium voice, optional),
`FAL_KEY` / `REPLICATE_API_TOKEN` (image fallback, optional).

`ADFORGE_STUB_MODE=true` keeps everything mock/stub-only: no API keys, no cost.

## Layout

- `core/`, `stages/`, `presets/`, `tools/` — pipeline code
- `clients/_template/` + 4 demo clients (clothing, jewellery, pos, restaurant) — demo-only data with mock phone numbers
- `library/` — fonts, music, sfx
- `remotion/` — motion-graphics notes
- `bootstrap_step0.py`, `make_ad.py`, `install_mac.sh` — entry points

## License

MIT — see [LICENSE](LICENSE).
