inline $map_cpp::iterator& ${it}_get_($it d) {
  if (!d.ctx) {
    throw std::runtime_error("expected a non-empty $it");
  }
  return *static_cast<$map_cpp::iterator*>(d.ctx);
}

inline void ${it}_free_($it d) {
  if (d.ctx) {
    delete static_cast<$map_cpp::iterator*>(d.ctx);
  }
}

inline $map_cpp& ${it}_get_map_($it d) {
  return *static_cast<$map_cpp*>(d.map_ctx);
}