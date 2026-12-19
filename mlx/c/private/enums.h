/* Copyright © 2023-2024 Apple Inc.                   */
/*                                                    */
/* This file is auto-generated. Do not edit manually. */
/*                                                    */

#ifndef MLX_ENUMS_PRIVATE_H
#define MLX_ENUMS_PRIVATE_H

#include <stdexcept>

#include "mlx/c/array.h"
#include "mlx/c/compile.h"
#include "mlx/c/device.h"
#include "mlx/c/fft.h"
#include "mlx/mlx.h"

namespace {
inline mlx_compile_mode mlx_compile_mode_to_c(mlx::core::CompileMode type) {
  switch (type) {
    case mlx::core::CompileMode::disabled:
      return MLX_COMPILE_MODE_DISABLED;
    case mlx::core::CompileMode::no_simplify:
      return MLX_COMPILE_MODE_NO_SIMPLIFY;
    case mlx::core::CompileMode::no_fuse:
      return MLX_COMPILE_MODE_NO_FUSE;
    case mlx::core::CompileMode::enabled:
      return MLX_COMPILE_MODE_ENABLED;
  }
  throw std::invalid_argument("invalid mlx::core::CompileMode");
}
inline mlx::core::CompileMode mlx_compile_mode_to_cpp(mlx_compile_mode type) {
  switch (type) {
    case MLX_COMPILE_MODE_DISABLED:
      return mlx::core::CompileMode::disabled;
    case MLX_COMPILE_MODE_NO_SIMPLIFY:
      return mlx::core::CompileMode::no_simplify;
    case MLX_COMPILE_MODE_NO_FUSE:
      return mlx::core::CompileMode::no_fuse;
    case MLX_COMPILE_MODE_ENABLED:
      return mlx::core::CompileMode::enabled;
  }
  throw std::invalid_argument("invalid mlx_compile_mode");
}
inline mlx_dtype mlx_dtype_to_c(mlx::core::Dtype type) {
  switch (type.val()) {
    case mlx::core::Dtype::Val::bool_:
      return MLX_BOOL;
    case mlx::core::Dtype::Val::uint8:
      return MLX_UINT8;
    case mlx::core::Dtype::Val::uint16:
      return MLX_UINT16;
    case mlx::core::Dtype::Val::uint32:
      return MLX_UINT32;
    case mlx::core::Dtype::Val::uint64:
      return MLX_UINT64;
    case mlx::core::Dtype::Val::int8:
      return MLX_INT8;
    case mlx::core::Dtype::Val::int16:
      return MLX_INT16;
    case mlx::core::Dtype::Val::int32:
      return MLX_INT32;
    case mlx::core::Dtype::Val::int64:
      return MLX_INT64;
    case mlx::core::Dtype::Val::float16:
      return MLX_FLOAT16;
    case mlx::core::Dtype::Val::float32:
      return MLX_FLOAT32;
    case mlx::core::Dtype::Val::float64:
      return MLX_FLOAT64;
    case mlx::core::Dtype::Val::bfloat16:
      return MLX_BFLOAT16;
    case mlx::core::Dtype::Val::complex64:
      return MLX_COMPLEX64;
  }
  throw std::invalid_argument("invalid mlx::core::Dtype");
}
inline mlx::core::Dtype mlx_dtype_to_cpp(mlx_dtype type) {
  switch (type) {
    case MLX_BOOL:
      return mlx::core::bool_;
    case MLX_UINT8:
      return mlx::core::uint8;
    case MLX_UINT16:
      return mlx::core::uint16;
    case MLX_UINT32:
      return mlx::core::uint32;
    case MLX_UINT64:
      return mlx::core::uint64;
    case MLX_INT8:
      return mlx::core::int8;
    case MLX_INT16:
      return mlx::core::int16;
    case MLX_INT32:
      return mlx::core::int32;
    case MLX_INT64:
      return mlx::core::int64;
    case MLX_FLOAT16:
      return mlx::core::float16;
    case MLX_FLOAT32:
      return mlx::core::float32;
    case MLX_FLOAT64:
      return mlx::core::float64;
    case MLX_BFLOAT16:
      return mlx::core::bfloat16;
    case MLX_COMPLEX64:
      return mlx::core::complex64;
  }
  throw std::invalid_argument("invalid mlx_dtype");
}
inline mlx_device_type mlx_device_type_to_c(
    mlx::core::Device::DeviceType type) {
  switch (type) {
    case mlx::core::Device::DeviceType::cpu:
      return MLX_CPU;
    case mlx::core::Device::DeviceType::gpu:
      return MLX_GPU;
  }
  throw std::invalid_argument("invalid mlx::core::Device::DeviceType");
}
inline mlx::core::Device::DeviceType mlx_device_type_to_cpp(
    mlx_device_type type) {
  switch (type) {
    case MLX_CPU:
      return mlx::core::Device::DeviceType::cpu;
    case MLX_GPU:
      return mlx::core::Device::DeviceType::gpu;
  }
  throw std::invalid_argument("invalid mlx_device_type");
}
inline mlx_fft_norm mlx_fft_norm_to_c(mlx::core::fft::FFTNorm type) {
  switch (type) {
    case mlx::core::fft::FFTNorm::Backward:
      return MLX_FFT_NORM_BACKWARD;
    case mlx::core::fft::FFTNorm::Ortho:
      return MLX_FFT_NORM_ORTHO;
    case mlx::core::fft::FFTNorm::Forward:
      return MLX_FFT_NORM_FORWARD;
  }
  throw std::invalid_argument("invalid mlx::core::fft::FFTNorm");
}
inline mlx::core::fft::FFTNorm mlx_fft_norm_to_cpp(mlx_fft_norm type) {
  switch (type) {
    case MLX_FFT_NORM_BACKWARD:
      return mlx::core::fft::FFTNorm::Backward;
    case MLX_FFT_NORM_ORTHO:
      return mlx::core::fft::FFTNorm::Ortho;
    case MLX_FFT_NORM_FORWARD:
      return mlx::core::fft::FFTNorm::Forward;
  }
  throw std::invalid_argument("invalid mlx_fft_norm");
}
} // namespace

#endif
