const express = require('express');
const app = express();
app.get('/api/users', function listUsers(req, res) { res.json([{id: 1}]); });
app.listen(process.env.PORT || 3000);
