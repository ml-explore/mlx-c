extern "C" $c ${c}_new(void) {
  try {
    return ${c}_new_();
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${c}_new_();
  }
}

extern "C" int ${c}_set($c* cls, const $c src) {
  try {
    ${c}_set_(*cls, ${c}_get_(src));
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${c}_free($c cls) {
  try {
    ${c}_free_(cls);
    return 0;
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
}

extern "C" $c ${c}_new_func($fun_ptr) {
  try {
    auto cpp_closure = [fun]($lambda_params) {
$lambda_body
    };
    return ${c}_new_(cpp_closure);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${c}_new_();
  }
}

extern "C" $c ${c}_new_func_payload($fun_ptr_payload, void* payload, void (*dtor)(void*)) {
  try {
    std::shared_ptr<void> cpp_payload = nullptr;
    if (dtor) {
      cpp_payload = std::shared_ptr<void>(payload, dtor);
    } else {
      cpp_payload = std::shared_ptr<void>(payload, [](void*) {});
    }
    auto cpp_closure = [fun, cpp_payload]($lambda_params) {
$lambda_body_pl
    };
    return ${c}_new_(cpp_closure);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${c}_new_();
  }
}

extern "C" int ${c}_apply($apply_params) {
  try {
$apply_body
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}$unary_impl