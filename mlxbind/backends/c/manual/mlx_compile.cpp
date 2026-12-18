extern "C" mlx_compile_cache mlx_compile_cache_new() {
  try {
    return mlx_compile_cache_new_();
  } catch (std::exception& e) {
    mlx_error(e.what());
  }
  return {nullptr};
}
extern "C" int mlx_compile_cache_free(mlx_compile_cache cache) {
  try {
    mlx_compile_cache_free_(cache);
    return 0;
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
}

