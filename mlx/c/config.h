/* Copyright © 2026 Apple Inc. */

#ifndef MLX_CONFIG_H
#define MLX_CONFIG_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * \defgroup config Configuration
 * Runtime values for the environment variables MLX reads through
 * `mlx::core::config`. Some are read only once, on first use.
 */
/**@{*/

/**
 * Values set on one thread until freed.
 */
typedef struct mlx_config_scoped_update_ {
  void* ctx;
} mlx_config_scoped_update;

/**
 * Set a value for the whole process.
 */
int mlx_config_update(const char* name, int value);

/**
 * Get the value in use on the calling thread.
 *
 * MLX may keep `default_value` for a name that is not set and use it itself.
 */
int mlx_config_get(int* res, const char* name, int default_value);

/**
 * Set `num` values on the calling thread. Arrays must be evaluated on the same
 * thread to use them.
 */
mlx_config_scoped_update
mlx_config_scoped_update_new(const char** names, const int* values, size_t num);

/**
 * Restore the previous values. Must be called on the thread that created the
 * update.
 */
int mlx_config_scoped_update_free(mlx_config_scoped_update update);

/**@}*/

#ifdef __cplusplus
}
#endif

#endif
