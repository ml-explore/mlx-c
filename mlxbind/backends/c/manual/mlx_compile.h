/**
 * Compile takes a function and returns a compiled function.
 */
typedef struct mlx_compile_cache_ {
  void* ctx;
} mlx_compile_cache;
mlx_compile_cache mlx_compile_cache_new(void);
int mlx_compile_cache_free(mlx_compile_cache cache);

