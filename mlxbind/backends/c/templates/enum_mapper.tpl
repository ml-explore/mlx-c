inline $c_type ${c_type}_to_c($cpp_type type) {
  switch ($to_c_expr) {
$to_c_cases
  }
  throw std::invalid_argument("invalid $cpp_type");
}
inline $cpp_type ${c_type}_to_cpp($c_type type) {
  switch (type) {
$to_cpp_cases
  }
  throw std::invalid_argument("invalid $c_type");
}
