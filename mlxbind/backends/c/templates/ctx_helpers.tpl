inline $c ${c}_new_() {
  return $c({nullptr});
}

inline $c ${c}_new_(const $cpp& s) {
  return $c({new $cpp(s)});
}

inline $c ${c}_new_($cpp&& s) {
  return $c({new $cpp(std::move(s))});
}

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

inline $cpp& ${c}_get_($c d) {
  if (!d.ctx) {
    throw std::runtime_error("expected a non-empty $c");
  }
  return *static_cast<$cpp*>(d.ctx);
}

inline void ${c}_free_($c d) {
  if (d.ctx) {
    delete static_cast<$cpp*>(d.ctx);
  }
}