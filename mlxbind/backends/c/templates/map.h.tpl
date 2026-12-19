/**
 * A string-to-$value_name map
 */
typedef struct ${m}_ {
  void* ctx;
} $m;

/**
 * Returns a new empty string-to-$value_name map.
 */
$m ${m}_new(void);
/**
 * Set map to provided src map.
 */
int ${m}_set($m* map, const $m src);
/**
 * Free a string-to-$value_name map.
 */
int ${m}_free($m map);
/**
 * Insert a new `value` at the specified `key` in the map.
 */
int ${m}_insert($m map, const char* key, $c_value value);
/**
 * Returns the value indexed at the specified `key` in the map.
 */
int ${m}_get($c_get_res value, const $m map, const char* key);

/**
 * An iterator over a string-to-$value_name map.
 */
typedef struct ${it}_ {
  void* ctx;
  void* map_ctx;
} $it;
/**
 * Returns a new iterator over the given map.
 */
$it ${it}_new($m map);
/**
 * Free iterator.
 */
int ${it}_free($it it);
/**
 * Increment iterator.
 */
int ${it}_next(const char** key, $c_get_res value, $it it);