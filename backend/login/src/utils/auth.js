const sessionStore = new Map();

function setuser(id, user) {
  sessionStore.set(id, user);
}

function getuser(id) {
  return sessionStore.get(id);
}

module.exports = { setuser, getuser };