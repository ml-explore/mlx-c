/**
 * A vector of $name.
 */
typedef struct ${v}_ {
  void* ctx;
} $v;
$v ${v}_new(void);
int ${v}_set($v* vec, const $v src);
int ${v}_free($v vec);
$v ${v}_new_data($data_ptr data, size_t size);
$v ${v}_new_value($value val);
int ${v}_set_data($v* vec, $data_ptr data, size_t size);
int ${v}_set_value($v* vec, $value val);
int ${v}_append_data($v vec, $data_ptr data, size_t size);
int ${v}_append_value($v vec, $value val);
size_t ${v}_size($v vec);
int ${v}_get($get_res res, const $v vec, size_t idx);