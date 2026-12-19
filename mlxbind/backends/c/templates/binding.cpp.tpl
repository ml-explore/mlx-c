extern "C" int $cname($params) {
  try {
    $body;
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}