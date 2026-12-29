/* Copyright © 2026 Apple Inc. */

#include <stdio.h>

#include "mlx/c/mlx.h"

static int check(const char* when, const char* name, int expected) {
  int value = 0;
  if (mlx_config_get(&value, name, 0) != 0) {
    return 1;
  }
  printf("%s: %s = %d\n", when, name, value);
  return value != expected;
}

int main(void) {
  const char* name = "MLX_MAX_MB_PER_BUFFER";
  int failed = 0;

  mlx_config_update(name, 100);
  failed |= check("process", name, 100);

  const char* names[] = {name};
  const int values[] = {1000};
  mlx_config_scoped_update update =
      mlx_config_scoped_update_new(names, values, 1);
  failed |= check("scoped", name, 1000);

  mlx_config_scoped_update_free(update);
  failed |= check("after", name, 100);

  return failed;
}
