const express = require('express');
const router = express.Router();

// Kamusi ya maneno ya live shopping
const DICT_SW_EN = {
  'bei': 'price', 'nguo': 'clothes', 'viatu': 'shoes', 'bidhaa': 'product',
  'onyesha': 'show', 'nionyeshe': 'show me', 'unionyeshe': 'show me',
  'geuza': 'turn', 'nyuma': 'back', 'ukubwa': 'size', 'ubora': 'quality',
  'stock': 'stock', 'ipo': 'is it available', 'patikana': 'available',
  'nitalipa': 'i will pay', 'vipi': 'how', 'ngapi': 'how much',
  'wapi': 'where', 'lini': 'when', 'asante': 'thank you', 'tafadhali': 'please',
  'nataka': 'i want', 'ninahitaji': 'i need', 'nitapata': 'will i get',
  'niambie': 'tell me', 'niletee': 'bring me', 'naweza': 'can i',
  'je': '', 'na': 'and', 'kwa': 'for', 'ya': 'of', 'za': 'of', 'wa': 'of',
  'hii': 'this', 'hiyo': 'that', 'hizo': 'those', 'hizi': 'these',
  'nzuri': 'good', 'bora': 'best', 'rahisi': 'cheap', 'ghali': 'expensive',
  'nyekundu': 'red', 'bluu': 'blue', 'nyeusi': 'black', 'nyeupe': 'white',
  'kijani': 'green', 'njano': 'yellow', 'rangi': 'color', 'pesa': 'money',
  'malipo': 'payment', 'usafirishaji': 'shipping', 'usafiri': 'delivery',
  'duka': 'shop', 'maduka': 'shops', 'muuzaji': 'seller', 'mteja': 'customer',
  'oda': 'order', 'agiza': 'order', 'nunua': 'buy', 'uza': 'sell', 'live': 'live',
  'sasa': 'now', 'leo': 'today', 'kesho': 'tomorrow', 'saa': 'time',
  'asubuhi': 'morning', 'jioni': 'evening', 'usiku': 'night',
  'gani': 'which', 'kiasi': 'amount', 'kiasi gani': 'how much',
  'picha': 'picture', 'video': 'video', 'sauti': 'sound', 'mtandao': 'network',
};

// Kamusi ya Kiswahili <-> Kichina (basic)
const DICT_SW_ZH = {
  'nioneshe': '给我看', 'nionyeshe': '给我看', 'unionyeshe': '给我看',
  'onyesha': '展示', 'nionesha': '给我看', 'nitumie': '发给我',
  'niambie': '告诉我', 'niletee': '拿给我', 'nataka': '我要',
  'ninahitaji': '我需要', 'naweza': '我可以', 'nunua': '买', 'agiza': '订购',
  'bei': '价格', 'nguo': '衣服', 'viatu': '鞋子', 'bidhaa': '商品',
  'geuza': '翻转', 'nyuma': '后面', 'ukubwa': '尺寸', 'ubora': '质量',
  'stock': '库存', 'ipo': '有货吗', 'patikana': '可买到',
  'vipi': '怎样', 'ngapi': '多少', 'wapi': '哪里', 'lini': '什么时候',
  'asante': '谢谢', 'tafadhali': '请', 'hii': '这个', 'hiyo': '那个',
  'hizo': '那些', 'hizi': '这些', 'nzuri': '好', 'bora': '最好',
  'rahisi': '便宜', 'ghali': '贵', 'nyekundu': '红色', 'bluu': '蓝色',
  'nyeusi': '黑色', 'nyeupe': '白色', 'kijani': '绿色', 'njano': '黄色',
  'rangi': '颜色', 'pesa': '钱', 'malipo': '付款', 'usafirishaji': '运输',
  'duka': '商店', 'muuzaji': '卖家', 'mteja': '买家', 'oda': '订单',
  'uza': '卖', 'sasa': '现在', 'leo': '今天', 'kesho': '明天',
  'gani': '哪个', 'kiasi': '数量', 'picha': '图片', 'video': '视频',
  'sauti': '声音', 'mtandao': '网络', 'live': '直播',
};


const DICT_EN_ZH = {
  'price': '价格', 'show': '展示', 'show me': '给我看', 'product': '商品',
  'clothes': '衣服', 'shoes': '鞋子', 'size': '尺寸', 'stock': '库存',
  'available': '有货', 'buy': '买', 'order': '订购', 'shop': '商店',
  'seller': '卖家', 'customer': '买家', 'thank you': '谢谢', 'please': '请',
  'how much': '多少钱', 'where': '哪里', 'when': '什么时候', 'this': '这个',
  'that': '那个', 'good': '好', 'cheap': '便宜', 'expensive': '贵',
  'red': '红色', 'blue': '蓝色', 'black': '黑色', 'white': '白色',
  'payment': '付款', 'shipping': '运输', 'now': '现在', 'today': '今天',
  'yes': '是', 'no': '不', 'hello': '你好',
};

function fallbackTranslate(text, from, to) {
  const clean = text.trim();
  const words = clean.replace(/[?]/g, '').split(/\s+/);

  if (from === 'sw' && to === 'en') {
    const out = words.map(w => DICT_SW_EN[w.toLowerCase()] !== undefined ? DICT_SW_EN[w.toLowerCase()] : w).filter(Boolean).join(' ');
    return out ? out.charAt(0).toUpperCase() + out.slice(1) + '?' : clean;
  }

  if (from === 'sw' && to === 'zh') {
    const out = words.map(w => DICT_SW_ZH[w.toLowerCase()] || w).join('');
    return out || clean;
  }

  if (from === 'en' && to === 'zh') {
    const out = words.map(w => DICT_EN_ZH[w.toLowerCase()] || w).join(' ');
    return out || clean;
  }

  if (from === 'en' && to === 'sw') {
    const reverse = {};
    for (const [k, v] of Object.entries(DICT_SW_EN)) reverse[v.toLowerCase()] = k;
    return words.map(w => reverse[w.toLowerCase()] || w).join(' ');
  }

  if (from === 'zh' && to === 'en') {
    // Basic reverse lookup
    const reverse = {};
    for (const [k, v] of Object.entries(DICT_SW_ZH)) reverse[v] = DICT_SW_EN[k] || k;
    for (const [k, v] of Object.entries(DICT_EN_ZH)) reverse[v] = k;
    return reverse[clean] || clean;
  }

  return clean;
}

async function callOpenRouter(prompt, systemPrompt = '') {
  const apiKey = process.env.OPENROUTER_API_KEY;
  if (!apiKey) return null;
  const model = process.env.AI_MODEL || 'meta-llama/llama-3.1-8b-instruct:free';
  try {
    const res = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
        'HTTP-Referer': 'https://sadofaraji76.github.io',
        'X-Title': 'Angaza Phase B',
      },
      body: JSON.stringify({
        model,
        messages: [
          ...(systemPrompt ? [{ role: 'system', content: systemPrompt }] : []),
          { role: 'user', content: prompt }
        ],
        max_tokens: 150,
      }),
    });
    const t = await res.text();
    if (!res.ok) return null;
    const data = JSON.parse(t);
    return data?.choices?.[0]?.message?.content?.trim() || null;
  } catch { return null; }
}

router.post('/co-host', async (req, res) => {
  try {
    const { question, product_name, price, stock_status, language = 'sw' } = req.body || {};
    if (!question) return res.status(400).json({ error: 'question required' });
    const sys = `Wewe ni AI Co-Host wa Angaza live shopping. Jibu kwa ufupi kwa lugha ya ${language}. Bidhaa: ${product_name || 'haijulikani'}, Bei: ${price || 'haijulikani'}, Stock: ${stock_status || 'haijulikani'}.`;
    let answer = await callOpenRouter(question, sys);
    const source = answer ? 'ai' : 'fallback';
    if (!answer) {
      const q = question.toLowerCase();
      if (q.includes('bei') || q.includes('price')) answer = `Bei ya ${product_name || 'bidhaa hii'} ni TSh ${Number(price || 0).toLocaleString()}.`;
      else if (q.includes('stock') || q.includes('ipo') || q.includes('patikana')) answer = `Hali ya stock: ${stock_status || 'unverified'}.`;
      else if (q.includes('size') || q.includes('ukubwa')) answer = `Tafadhali omba Ask-to-See ili muuzaji aonyeshe ukubwa live.`;
      else answer = `Asante kwa swali lako kuhusu ${product_name || 'bidhaa'}. Muuzaji atakujibu hivi karibuni.`;
    }
    res.json({ answer, source });
  } catch { res.json({ answer: 'Samahani, kuna hitilafu ndogo.', source: 'error' }); }
});

router.post('/translate', async (req, res) => {
  try {
    const { text, from = 'sw', to = 'en' } = req.body || {};
    if (!text) return res.status(400).json({ error: 'text required' });
    let translated = await callOpenRouter(`Translate from ${from} to ${to}: ${text}`, 'You are a translator. Reply with translation only.');
    const source = translated ? 'ai' : 'fallback';
    if (!translated) translated = fallbackTranslate(text, from, to);
    res.json({ translated, from, to, source });
  } catch { res.json({ translated: text, from, to, source: 'error' }); }
});

router.post('/seller-insights', async (req, res) => {
  try {
    const { questions = [], orders = 0, viewers = 0 } = req.body || {};
    const topQuestions = questions.slice(0, 3);
    res.json({ summary: `Watazamaji ${viewers}, oda ${orders}.`, top_questions: topQuestions });
  } catch { res.json({ summary: 'Hakuna data.', top_questions: [] }); }
});

module.exports = router;
