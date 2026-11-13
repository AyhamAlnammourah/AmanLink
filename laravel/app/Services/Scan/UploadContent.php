<?php
namespace App\Services\Scan;
use Illuminate\Http\UploadedFile;
final class UploadContent {
 public static function image(UploadedFile $file):bool {
  $size=$file->getSize();if(!$size || $size>5*1024*1024)return false;
  $info=@getimagesize($file->getRealPath());
  return $info && in_array($info[2],[IMAGETYPE_JPEG,IMAGETYPE_PNG,IMAGETYPE_WEBP],true)
   && $info[0]>0 && $info[1]>0 && $info[0]*$info[1]<=20_000_000;
 }
 public static function email(UploadedFile $file):bool {
  if(!$file->getSize() || $file->getSize()>5*1024*1024)return false;
  $stream=fopen($file->getRealPath(),'rb');if(!$stream)return false;
  try{$head=fread($stream,65536);}finally{fclose($stream);}
  $head=preg_split('/\r?\n\r?\n/',$head,2)[0];
  return !str_contains($head,"\0") && preg_match('/^(From|Received|Return-Path|Authentication-Results|Subject|MIME-Version):/im',$head)===1;
 }
}
