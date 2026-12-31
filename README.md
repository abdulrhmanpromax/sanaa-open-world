# صنعاء — عالم مفتوح (جولة آية إلى جولة النصر)

لعبة عالم مفتوح ثلاثية الأبعاد تعمل مباشرة في المتصفح (WebGL 2 / Three.js) بدون أي سيرفر خلفي، مبنية على بيانات جغرافية حقيقية لمنطقة **جولة آية — جولة النصر — شارع النصر** في صنعاء بمساحة **1.77 كم × 2.34 كم**.

## المميزات
- **خريطة وتضاريس حقيقية (`219 KB`):** 455 طريقًا حقيقيًا من OpenStreetMap، و3,800 مبنى حقيقي من Microsoft Global ML Building Footprints، وتضاريس حقيقية من Copernicus/SRTM DEM.
- **مركبات 3D حقيقية (`.glb` + Meshopt):** تويوتا هيلكس/شاص، تويوتا كورولا، تويوتا كامري، دباب سوزوكي، وتويوتا جيب SW4 مع حركة مرور وسيارات متوقفة.
- **شخصية متحركة + مشاة يمنيون + سماء HDRI:** دعم تحميل مجسمات `.glb` وبيئات `.hdr` للنهار والغروب والليل المرصع بالنجوم.
- **استضافة مجانية 100%:** ملفات ثابتة بالكامل قابلة للنشر مباشرة على **GitHub Pages** أو **Cloudflare Pages** أو **Vercel**.

## التشغيل محليًا
```bash
python3 -m http.server 8080
```
ثم افتح المتصفح على: `http://localhost:8080`

## الحقوق والمصادر
- الطرق والمعالم: © مساهمو [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL 1.0)
- المباني: Microsoft Global ML Building Footprints (CDLA-Permissive-2.0)
- التضاريس: Copernicus DEM GLO-30 / SRTM
- مجسمات السيارات: راجع [assets/MODELS_CREDITS.md](assets/MODELS_CREDITS.md)
