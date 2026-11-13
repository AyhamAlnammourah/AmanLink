<?php
namespace App\Services\Web;
use App\Models\{PlatformSetting,TeamMember};use Illuminate\Support\Facades\Schema;
final class PublicContent {
 public function apply():void {
  if(!Schema::hasTable('platform_settings'))return;
  foreach(PlatformSetting::whereIn('key',['controller_ar','controller_en','contact_email'])->pluck('value','key') as $key=>$value)config(['legal.'.$key=>$value]);
 }
 public function team(){return Schema::hasTable('team_members')?TeamMember::where('published',true)->orderBy('sort_order')->orderBy('id')->get():collect();}
 public function saveIdentity(array $data):void {foreach(['controller_ar','controller_en','contact_email'] as $key)PlatformSetting::updateOrCreate(['key'=>$key],['value'=>$data[$key]??null]);}
}
