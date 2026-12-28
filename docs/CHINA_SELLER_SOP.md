# ANGAZA — China Seller Onboarding SOP (v1)

## Awamu 1: Cross-Border Export (sasa, bila ICP)
Lengo: Wauzaji wa Guangzhou/Shenzhen/Yiwu/Foshan kuuza kwenda Tanzania kupitia ANGAZA.

### Mahitaji ya Mzabuni
- Jina la biashara, mji, aina ya bidhaa (Boutique/Electronics/Home/Construction)
- **Chinese business license (营业执照)** au uthibitisho wa kampuni
- **WeChat ID** ya biashara (itafanyiwa kazi kwenye Storefront)
- Simu/WhatsApp ya kimataifa (kama ipo)
- Picha za bidhaa (au ziweke kwenye rafu/zone)
- Njia ya usafirishaji: Air (siku 7–12) au Sea (siku 35–45)
- MOQ, bei kwa **CNY**, na bei ya **TSh** (≈ CNY × 360)
- Njia ya malipo: WeChat Pay/Alipay kwa wanunuzi wa China, M-Pesa kwa wanunuzi wa Tanzania

### Hatua za Kuingiza Duka
1. **Usajili**: Andika duka kwenye ANGAZA (`POST /api/v1/stores` au `#/admin`).
2. **Data ya duka**: Jina, mji, kategoria, `wechat`, njia za malipo, delivery.
3. **Rafu/Zones**: Weka zones 3–4 (mfano: Simu & Vifaa, Chaja & Betri, Sauti & Taa, Taa).
4. **Bidhaa**: Ingiza bidhaa kwa **CNY** na TSh, stock, picha.
5. **Kamera/Live**:
   - `#/admin` → Cameras & Wi-Fi Devices → Ongeza kamera (Slot 0–3) + Wi-Fi SSID.
   - Stream URL: HLS/MP4 (au RTMP→HLS kwa media server ya baadaye).
   - Kwa China Bara: epuka YouTube iframe; tumia MP4/HLS.
6. **Malipo**: Weka njia zako mwenyewe za malipo (M-Pesa, benki, WeChat Pay/Alipay). ANGAZA haishiki pesa.
7. **Jaribio la Oda**: Weka bidhaa kapuni → Order → thibitisha `ORD-XXXX` kwenye `#/picker`.
8. **Go Live**: Opereta (`#/operator`) aweka Banner + Flash Offer (hiari), Pin to Order.

### Mkataba wa Msingi (Vipengele Muhimu)
- ANGAZA ni jukwaa la oda/live; mnunuzi analipa muuzaji moja kwa moja; muuzaji analipa ANGAZA ada ya subscription tu.
- Mzabuni anahakikisha ubora, picha halisi, na muda wa kusafirisha.
- Usafirishaji/kodi ya forodha: eleza wazi nani analipa kabla ya oda.
- Uhakiki (verification): license, WeChat, na uthibitisho wa bidhaa.

## Awamu 2: China Mainland (baadaye)
- WeChat Mini Program (小程序) kwa watumiaji wa China
- ICP filing + server China/HK/Singapore
- Alibaba OSS / Tencent COS kwa picha/video
- WeChat Pay / Alipay merchant account
- Douyin / WeChat Channels live streaming

## Checklist ya Haraka
- [ ] License imethibitishwa
- [ ] WeChat ID imewekwa kwenye duka
- [ ] Bei CNY + TSh zimewekwa
- [ ] Njia ya malipo ya muuzaji imewekwa
- [ ] Rafu 3+ na bidhaa 9+
- [ ] Kamera/stream URL imepair
- [ ] Test order imefanikiwa
