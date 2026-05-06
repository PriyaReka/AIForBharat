import api from './client';

export async function login(username, password) {
  const params = new URLSearchParams();
  params.append('username', username);
  params.append('password', password);
  const { data } = await api.post('/auth/token', params, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  });
  return data;
}

export async function fetchMe() {
  const { data } = await api.get('/auth/me');
  return data;
}

export async function listTenders() {
  const { data } = await api.get('/tenders');
  return data;
}

export async function createTender(payload) {
  const { data } = await api.post('/tenders', payload);
  return data;
}

export async function getTender(id) {
  const { data } = await api.get(`/tenders/${id}`);
  return data;
}

export async function uploadExtractRulebook(tenderId, file) {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post(
    `/tenders/${tenderId}/rulebook/upload-extract`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  );
  return data;
}

export async function approveRulebook(tenderId) {
  const { data } = await api.post(`/tenders/${tenderId}/rulebook/approve`);
  return data;
}

export async function listBidders(tenderId) {
  const { data } = await api.get(`/tenders/${tenderId}/bidders`);
  return data;
}

export async function addBidder(tenderId, bidderName) {
  const { data } = await api.post(`/tenders/${tenderId}/bidders`, {
    bidder_name: bidderName,
  });
  return data;
}

export async function uploadBidderDocs(tenderId, bidderId, files) {
  const form = new FormData();
  Array.from(files).forEach((f) => form.append('files', f));
  const { data } = await api.post(
    `/tenders/${tenderId}/bidders/${bidderId}/documents`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  );
  return data;
}

export async function evaluateBidder(tenderId, bidderId) {
  const { data } = await api.post(
    `/tenders/${tenderId}/bidders/${bidderId}/evaluate`
  );
  return data;
}

export async function fetchAuditReport(tenderId) {
  const { data } = await api.get(`/tenders/${tenderId}/audit-report`);
  return data;
}

export async function officerOverride(evaluationId, newVerdict, reason) {
  const { data } = await api.post(`/evaluations/${evaluationId}/override`, {
    new_verdict: newVerdict,
    reason,
  });
  return data;
}
