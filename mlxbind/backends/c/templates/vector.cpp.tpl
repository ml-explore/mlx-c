extern "C" $v ${v}_new(void) {
  try {
    return ${v}_new_({});
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${v}_new_();
  }
}

extern "C" int ${v}_set($v* vec, const $v src) {
  try {
    ${v}_set_(*vec, ${v}_get_(src));
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${v}_free($v vec) {
  try {
    ${v}_free_(vec);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" $v ${v}_new_data($data_ptr data, size_t size) {
  try {
    $cpp_vec cpp_arrs;
    cpp_arrs.reserve(size);
    for (size_t i = 0; i < size; i++) {
      cpp_arrs.push_back($push_data);
    }
    return ${v}_new_(std::move(cpp_arrs));
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${v}_new_();
  }
}

extern "C" $v ${v}_new_value($value val) {
  try {
    return ${v}_new_($new_value_init);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${v}_new_();
  }
}

extern "C" int ${v}_set_data($v* vec_, $data_ptr data, size_t size) {
  try {
    $cpp_vec cpp_arrs;
    cpp_arrs.reserve(size);
    for (size_t i = 0; i < size; i++) {
      cpp_arrs.push_back($push_data);
    }
    ${v}_set_(*vec_, std::move(cpp_arrs));
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${v}_set_value($v* vec_, $value val) {
  try {
    ${v}_set_(*vec_, $set_value_expr);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${v}_append_data($v vec, $data_ptr data, size_t size) {
  try {
    for (size_t i = 0; i < size; i++) {
      ${v}_get_(vec).push_back($push_data);
    }
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${v}_append_value($v vec, $value value) {
  try {
    ${v}_get_(vec).push_back($push_value);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${v}_get($get_res res, const $v vec, size_t index) {
  try {
    $get_assign;
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" size_t ${v}_size($v vec) {
  try {
    return ${v}_get_(vec).size();
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 0;
  }
}