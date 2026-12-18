inline $c& ${c}_set_($c& d, const $cpp& s) {
  if (d.ctx) {
    *static_cast<$cpp*>(d.ctx) = s;
  } else {
    d.ctx = new $cpp(s);
  }
  return d;
}

inline $c& ${c}_set_($c& d, $cpp&& s) {
  if (d.ctx) {
    *static_cast<$cpp*>(d.ctx) = std::move(s);
  } else {
    d.ctx = new $cpp(std::move(s));
  }
  return d;
}