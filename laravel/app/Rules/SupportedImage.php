<?php
namespace App\Rules;
use Closure;
use Illuminate\Contracts\Validation\ValidationRule;
use Illuminate\Http\UploadedFile;
final class SupportedImage implements ValidationRule {
 public function validate(string $attribute,mixed $value,Closure $fail):void {
  if(!$value instanceof UploadedFile || !\App\Services\Scan\UploadContent::image($value))$fail(__('security.invalid_image'));
 }
}
