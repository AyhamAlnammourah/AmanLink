<?php
namespace App\Services;
use App\Models\CommunityReport;
use Illuminate\Validation\ValidationException;
final class CommunityReports {
 public function submit(string $category,string $target=''):void {
  if($category==='phone'){$target=preg_replace('/[\s().-]/','',trim($target));if(!preg_match('/^\+[1-9][0-9]{7,14}$/D',$target))throw ValidationException::withMessages(['target'=>__('product.phone_format')]);}
  if($category==='message')$target='metadata-only-message';
  CommunityReport::create(['category'=>$category,'target'=>'','description'=>'','target_hash'=>hash_hmac('sha256',strtolower(trim($target)),config('app.key'))]);
 }
}
