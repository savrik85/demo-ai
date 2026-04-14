const jsonServer = require('json-server');
const path = require('path');

const API_VERSION = process.env.API_VERSION || 'v1';
const PORT = Number(process.env.PORT) || 4000;
const TOKEN = process.env.API_TOKEN || 'dev-token';

const VALID_CURRENCIES_V1 = ['CZK', 'EUR', 'USD'];
const VALID_CURRENCIES_V2 = ['CZK', 'EUR', 'USD', 'GBP'];
const IBAN_RE = /^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/;

const server = jsonServer.create();
const router = jsonServer.router(path.join(__dirname, 'db.json'));
const middlewares = jsonServer.defaults({ logger: true });

server.use(middlewares);
server.use(jsonServer.bodyParser);

server.use((req, res, next) => {
  const auth = req.headers['authorization'] || '';
  if (!auth.startsWith('Bearer ')) {
    return res.status(401).json({ error: 'unauthorized', message: 'Bearer token required' });
  }
  if (auth.slice(7) !== TOKEN) {
    return res.status(401).json({ error: 'unauthorized', message: 'Invalid token' });
  }
  next();
});

function validateAccount(req, res, next) {
  const b = req.body || {};
  const currencies = API_VERSION === 'v2' ? VALID_CURRENCIES_V2 : VALID_CURRENCIES_V1;
  if (!b.iban || !IBAN_RE.test(b.iban)) {
    return res.status(400).json({ error: 'validation', field: 'iban', message: 'Invalid IBAN format' });
  }
  if (!b.currency || !currencies.includes(b.currency)) {
    return res.status(400).json({ error: 'validation', field: 'currency', message: `Must be one of ${currencies.join(',')}` });
  }
  if (b.balance === undefined || typeof b.balance !== 'number' || b.balance < 0) {
    return res.status(400).json({ error: 'validation', field: 'balance', message: 'Must be number >= 0' });
  }
  if (!b.owner || typeof b.owner !== 'string') {
    return res.status(400).json({ error: 'validation', field: 'owner', message: 'Required' });
  }
  next();
}

function validateTransaction(req, res, next) {
  const b = req.body || {};
  const currencies = API_VERSION === 'v2' ? VALID_CURRENCIES_V2 : VALID_CURRENCIES_V1;
  if (typeof b.amount !== 'number') {
    return res.status(400).json({ error: 'validation', field: 'amount', message: 'Must be number' });
  }
  if (!b.currency || !currencies.includes(b.currency)) {
    return res.status(400).json({ error: 'validation', field: 'currency', message: `Must be one of ${currencies.join(',')}` });
  }
  if (!b.counterpartyIban || !IBAN_RE.test(b.counterpartyIban)) {
    return res.status(400).json({ error: 'validation', field: 'counterpartyIban', message: 'Invalid IBAN' });
  }
  if (API_VERSION === 'v2') {
    if (!b.purpose || typeof b.purpose !== 'string' || b.purpose.length < 3) {
      return res.status(400).json({ error: 'validation', field: 'purpose', message: 'Required, min 3 chars' });
    }
  }
  next();
}

server.post('/api/v1/accounts', validateAccount);

server.post('/api/v1/accounts/:id/transactions', (req, res) => {
  const accountId = req.params.id;
  const db = router.db;
  const account = db.get('accounts').find({ id: accountId }).value();
  if (!account) {
    return res.status(404).json({ error: 'not_found', message: `Account ${accountId} not found` });
  }
  validateTransaction(req, res, () => {
    const tx = {
      id: `tx_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
      accountId,
      amount: req.body.amount,
      currency: req.body.currency,
      counterpartyIban: req.body.counterpartyIban,
      purpose: req.body.purpose || null,
      createdAt: new Date().toISOString(),
    };
    db.get('transactions').push(tx).write();
    res.status(201).json(tx);
  });
});

server.get('/api/v1/accounts/:id/transactions', (req, res) => {
  const accountId = req.params.id;
  const db = router.db;
  const account = db.get('accounts').find({ id: accountId }).value();
  if (!account) {
    return res.status(404).json({ error: 'not_found', message: `Account ${accountId} not found` });
  }
  const fromKey = API_VERSION === 'v2' ? 'dateFrom' : 'from';
  const toKey = API_VERSION === 'v2' ? 'dateTo' : 'to';
  const from = req.query[fromKey];
  const to = req.query[toKey];
  let txs = db.get('transactions').filter({ accountId }).value();
  if (from) txs = txs.filter((t) => t.createdAt >= from);
  if (to) txs = txs.filter((t) => t.createdAt <= to);
  res.json({ items: txs, total: txs.length });
});

if (API_VERSION !== 'v2') {
  server.post('/api/v1/cards', (req, res, next) => {
    const b = req.body || {};
    if (!b.accountId || !b.holderName) {
      return res.status(400).json({ error: 'validation', message: 'accountId and holderName required' });
    }
    const card = {
      id: `card_${Date.now()}`,
      accountId: b.accountId,
      holderName: b.holderName,
      type: b.type || 'DEBIT',
      createdAt: new Date().toISOString(),
    };
    router.db.get('cards').push(card).write();
    res.status(201).json(card);
  });
} else {
  server.post('/api/v1/cards', (req, res) => {
    res.status(410).json({ error: 'gone', message: 'Endpoint removed in API v2. Use POST /api/v1/card-applications.' });
  });
}

server.use(
  jsonServer.rewriter({
    '/api/v1/accounts': '/accounts',
    '/api/v1/accounts/:id': '/accounts/:id',
    '/api/v1/cards': '/cards',
    '/api/v1/cards/:id': '/cards/:id',
  })
);

server.use((req, res, next) => {
  if (req.path === '/') {
    return res.json({ service: 'MiniBank', version: API_VERSION, token: 'Bearer required' });
  }
  next();
});

server.use(router);

server.listen(PORT, () => {
  console.log(`MiniBank API (version=${API_VERSION}) listening on :${PORT}`);
});
