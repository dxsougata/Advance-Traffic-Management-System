const { getuser } = require('../utils/auth');

module.exports = function authMiddleware(req, res, next) {
  const userUid = req.cookies && req.cookies.uuid;
  if (!userUid) return next();
  const user = getuser(userUid);
  if (!user) return next();
  req.user = user;
  next();
};