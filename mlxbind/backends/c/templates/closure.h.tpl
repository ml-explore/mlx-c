typedef struct ${c}_ {
  void* ctx;
} $c;
$c ${c}_new(void);
int ${c}_free($c cls);
$c ${c}_new_func($fun_ptr);
$c ${c}_new_func_payload($fun_ptr_payload, void* payload, void (*dtor)(void*));
int ${c}_set($c* cls, const $c src);
int ${c}_apply($apply_params);$unary_decl