extern "C" $c ${c}_new_unary(int (*fun)(mlx_array*, const mlx_array)) {
  try {
    auto cpp_closure = [fun](const std::vector<mlx::core::array>& cpp_input) {
      if (cpp_input.size() != 1) {
        throw std::runtime_error("closure: expected unary input");
      }
      auto input = mlx_array_new_(cpp_input[0]);
      auto res = mlx_array_new_();
      auto status = fun(&res, input);
      mlx_array_free(input);
      if (status) {
        mlx_array_free(res);
        throw std::runtime_error("mlx_closure returned a non-zero value");
      }
      std::vector<mlx::core::array> cpp_res = {mlx_array_get_(res)};
      mlx_array_free(res);
      return cpp_res;
    };
    return ${c}_new_(cpp_closure);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${c}_new_();
  }
}