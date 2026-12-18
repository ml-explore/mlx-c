extern "C" $m ${m}_new(void) {
  try {
    return ${m}_new_({});
  } catch (std::exception& e) {
    mlx_error(e.what());
    return ${m}_new_();
  }
}

extern "C" int ${m}_set($m* map, const $m src) {
  try {
    ${m}_set_(*map, ${m}_get_(src));
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${m}_free($m map) {
  try {
    ${m}_free_(map);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${m}_insert($m map, const char* key, $c_value value) {
  try {
    ${m}_get_(map).insert_or_assign(std::string(key), $insert_conv);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int ${m}_get($c_get_res value, const $m map, const char* key) {
  try {
    auto search = ${m}_get_(map).find(std::string(key));
    if (search == ${m}_get_(map).end()) {
      return 2;
    } else {
      $get_assign;
      return 0;
    }
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
}

extern "C" $it ${it}_new($m map) {
  try {
    auto& cpp_map = ${m}_get_(map);
    return $it{
        new $map_cpp::iterator(cpp_map.begin()), &cpp_map};
  } catch (std::exception& e) {
    mlx_error(e.what());
    return $it{0};
  }
}

extern "C" int ${it}_next(const char** key, $c_get_res value, $it it) {
  try {
    if (${it}_get_(it) == ${it}_get_map_(it).end()) {
      return 2;
    } else {
      *key = ${it}_get_(it)->first.data();
      $iter_assign;
      ${it}_get_(it)++;
      return 0;
    }
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
}

extern "C" int ${it}_free($it it) {
  try {
    ${it}_free_(it);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}