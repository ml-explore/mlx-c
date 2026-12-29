/* Copyright © 2026 Apple Inc. */

#include "mlx/c/config.h"
#include "mlx/c/error.h"
#include "mlx/config.h"

extern "C" int mlx_config_update(const char* name, int value) {
  try {
    mlx::core::config::update(name, value);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" int mlx_config_get(int* res, const char* name, int default_value) {
  try {
    *res = mlx::core::config::get(name, default_value);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}

extern "C" mlx_config_scoped_update mlx_config_scoped_update_new(
    const char** names,
    const int* values,
    size_t num) {
  try {
    mlx::core::config::ConfigDict configs;
    for (size_t i = 0; i < num; i++) {
      configs.insert(configs.end(), {names[i], values[i]});
    }
    return {new mlx::core::config::ScopedUpdate(std::move(configs))};
  } catch (std::exception& e) {
    mlx_error(e.what());
    return {nullptr};
  }
}

extern "C" int mlx_config_scoped_update_free(mlx_config_scoped_update update) {
  try {
    delete static_cast<mlx::core::config::ScopedUpdate*>(update.ctx);
  } catch (std::exception& e) {
    mlx_error(e.what());
    return 1;
  }
  return 0;
}
