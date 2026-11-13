<?php
namespace App\Http\Controllers;
use App\Models\{TeamMember,PlatformSetting};use App\Services\Web\PublicContent;use Illuminate\Http\Request;
final class PublicContentController extends Controller {
 public function index(){return view('admin.content',['settings'=>PlatformSetting::pluck('value','key'),'team'=>TeamMember::orderBy('sort_order')->get()]);}
 private function values(Request $r,array $rules):array {$v=\Illuminate\Support\Facades\Validator::make($r->only(array_keys($rules)),$rules,['*'=>__('smart.invalid')]);$r->replace([]);return $v->validate();}
 public function identity(Request $r,PublicContent $content){$v=$this->values($r,['controller_ar'=>'nullable|string|max:160','controller_en'=>'nullable|string|max:160','contact_email'=>'nullable|email|max:254']);$content->saveIdentity($v);return back()->with('success',__('product.content_saved'));}
 public function member(Request $r,?TeamMember $member=null){$v=$this->values($r,['name_ar'=>'required|string|max:120','name_en'=>'required|string|max:120','role_ar'=>'required|string|max:160','role_en'=>'required|string|max:160','public_email'=>'nullable|email|max:254','sort_order'=>'required|integer|min:0|max:10000','published'=>'nullable|boolean','publication_consent'=>'accepted_if:published,1']);$v['published']=(bool)($v['published']??false);unset($v['publication_consent']);($member??new TeamMember)->fill($v)->save();return back()->with('success',__('product.content_saved'));}
 public function destroy(Request $r,TeamMember $member){$r->validate(['confirm'=>'accepted']);$member->delete();return back()->with('success',__('product.content_saved'));}
}
