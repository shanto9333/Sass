FlowCut Edge TTS Server চালানোর নিয়ম
====================================

এই সার্ভারটা cPanel এ চলবে না। আলাদা জায়গায় চালাতে হবে। তিনটা সহজ উপায়:

উপায় ১: Render (ফ্রি দিয়ে শুরু)
1. render.com এ অ্যাকাউন্ট খুলুন।
2. এই tts-server ফোল্ডারটা GitHub রিপোতে তুলুন, অথবা Render এ New Web Service বানিয়ে ফোল্ডারটা দিন।
3. Build Command: pip install -r requirements.txt
4. Start Command: python main.py
5. Environment এ TTS_API_KEY নামে নিজের বানানো লম্বা গোপন key বসান।
6. Deploy হলে URL পাবেন, যেমন https://flowcut-tts.onrender.com
7. ব্রাউজারে URL/health খুললে {"ok": true} দেখালে সার্ভার ঠিক আছে।
8. FlowCut অ্যাডমিন প্যানেল > সাইট সেটিংস > পেমেন্ট ও সার্ভার সেটিংস এ TTS Server URL আর একই TTS API Key বসান।

খেয়াল রাখুন: Render ফ্রি প্ল্যানে সার্ভার ঘুমিয়ে যায়, প্রথম ভয়েস বানাতে ৩০ থেকে ৬০ সেকেন্ড লাগতে পারে।

উপায় ২: Railway
1. railway.app এ New Project > Deploy from GitHub, tts-server ফোল্ডারটা দিন।
2. Variables এ TTS_API_KEY বসান।
3. Settings থেকে Public Domain বানান, সেই URL অ্যাডমিন প্যানেলে বসান।

উপায় ৩: নিজের VPS (সবচেয়ে ভালো)
1. সার্ভারে Python 3.10+ থাকতে হবে।
2. pip install -r requirements.txt
3. TTS_API_KEY=আপনার-key PORT=8000 python main.py
4. স্থায়ীভাবে চালাতে systemd বা pm2 ব্যবহার করুন, সামনে Nginx দিয়ে HTTPS করুন।
5. Docker থাকলে: docker build -t flowcut-tts . তারপর docker run -e TTS_API_KEY=আপনার-key -p 8000:8000 flowcut-tts

পরীক্ষা:
curl https://your-tts-url/health
curl -X POST https://your-tts-url/tts -H "X-API-Key: আপনার-key" -H "Content-Type: application/json" -d "{\"text\":\"আসসালামু আলাইকুম, FlowCut এ স্বাগতম\",\"voice_id\":\"nabanita\"}" --output test.mp3

ভয়েস তালিকা:
nabanita = bn-BD-NabanitaNeural (বাংলাদেশ, মহিলা)
pradeep  = bn-BD-PradeepNeural (বাংলাদেশ, পুরুষ)
tanishaa = bn-IN-TanishaaNeural
bashkar  = bn-IN-BashkarNeural
aria     = en-US-AriaNeural
guy      = en-US-GuyNeural
swara    = hi-IN-SwaraNeural
