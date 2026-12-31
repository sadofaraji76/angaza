import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:3001';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

export const api = {
  health: () => client.get('/health').then(r => r.data),
  liveproof: {
    request: (data) => client.post('/api/liveproof/request', data).then(r => r.data),
    submit: (data) => client.post('/api/liveproof/submit', data).then(r => r.data),
    get: (productId) => client.get(`/api/liveproof/${productId}`).then(r => r.data),
  },
  askToSee: {
    create: (data) => client.post('/api/ask-to-see', data).then(r => r.data),
    vote: (id) => client.post(`/api/ask-to-see/${id}/vote`).then(r => r.data),
    getByLive: (liveId) => client.get(`/api/ask-to-see/live/${liveId}`).then(r => r.data),
  },
  replay: {
    addChapter: (data) => client.post('/api/replay/chapter', data).then(r => r.data),
    getByLive: (liveId) => client.get(`/api/replay/live/${liveId}`).then(r => r.data),
  },
  inventory: {
    update: (productId, data) => client.patch(`/api/inventory/${productId}`, data).then(r => r.data),
    get: (productId) => client.get(`/api/inventory/${productId}`).then(r => r.data),
  },
  trust: {
    get: (sellerId) => client.get(`/api/trust/${sellerId}`).then(r => r.data),
  },
  ai: {
    coHost: (data) => client.post('/api/ai/co-host', data).then(r => r.data),
    translate: (data) => client.post('/api/ai/translate', data).then(r => r.data),
    sellerInsights: (data) => client.post('/api/ai/seller-insights', data).then(r => r.data),
  },
};
