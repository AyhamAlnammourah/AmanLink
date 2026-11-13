<?php
namespace Tests\Feature;
use App\Models\{User,ScanFeedback,EvaluationRun,ConsentLog};
use App\Services\{EvaluationLab,ScanFeedbackService};
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\{DB,Http};
use Illuminate\Validation\ValidationException;
use Tests\TestCase;
final class EvaluationLabV2Test extends TestCase {
 protected function setUp():void {parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();}
 private function user(string $email='evaluation-user@example.test'):User {$u=User::create(['name'=>'Synthetic evaluation fixture','email'=>$email,'provider'=>'google','provider_id'=>'subject-'.$email]);$u->forceFill(['email_verified_at'=>now()])->save();return $u;}
 private function admin():User {config(['amanlink.admin_email'=>'evaluation-admin@example.test']);return $this->user('evaluation-admin@example.test');}
 private function csv():string{return "text,url,label,source,kind\n\"موعدنا غدا\",,no_warning,synthetic-test,synthetic\n\"Send your OTP immediately\",https://example.test,potential_threat,synthetic-test,real\n";}
 private function responseFixture():array {return json_decode(file_get_contents(base_path('../engine/tests/data/evaluation_v2_report_fixture.json')),true);}
 private function capture(User $u,string $text='PRIVATE_SYNTHETIC_MESSAGE',string $type='sms',bool $available=true):string {
  return app(ScanFeedbackService::class)->capture(['scan_type'=>$type,'threat_level'=>'use_caution','details'=>$available?[]:['analysis_status'=>'inconclusive'],'analysis'=>['rules_sha256'=>str_repeat('a',64)]],$u,['text'=>$text]);
 }
 private function values(string $token,bool $raw=false):array {return ['feedback_payload'=>$token,'assessment'=>'incorrect','expected'=>'potential_threat','consent'=>1,'store_raw'=>$raw?1:0,'kind'=>'real','content_permission'=>$raw?1:0];}
 public function test_exact_csv_utf8_bom_and_duplicates_across_partitions():void {
  $lab=app(EvaluationLab::class);$rows=$lab->parse(UploadedFile::fake()->createWithContent('arabic.csv',"\xEF\xBB\xBF".$this->csv()));$this->assertSame('موعدنا غدا',$rows[0]['text']);$this->assertCount(2,$rows);
  foreach(["id,text,label,origin\n1,x,phishing,real",str_replace('موعدنا غدا',"\xFF",$this->csv()),str_replace('Send your OTP immediately','موعدنا غدا',str_replace('https://example.test','',$this->csv()))] as $invalid){try{$lab->parse(UploadedFile::fake()->createWithContent('bad.csv',$invalid));$this->fail('Invalid data accepted');}catch(ValidationException $e){$this->assertArrayHasKey('dataset',$e->errors());}}
 }
 public function test_metadata_report_projection_strips_unexpected_raw_engine_fields():void {
  $data=$this->responseFixture();$data['text']='PRIVATE_RAW';$data['groups']['real']['sms']['en']['url']='PRIVATE_URL';$data['rows'][0]['text']='PRIVATE_ROW';
  $safe=app(EvaluationLab::class)->project($data);$this->assertStringNotContainsString('PRIVATE_',json_encode($safe));$this->assertArrayNotHasKey('all',$safe['groups']);
 }
 public function test_admin_upload_requires_consent_and_saves_only_projected_report():void {
  $admin=$this->admin();$this->actingAs($admin)->post('/admin/evaluation/v2',['dataset'=>UploadedFile::fake()->createWithContent('data.csv',$this->csv())])->assertSessionHasErrors('consent');
  Http::fake(['*'=>Http::response($this->responseFixture())]);
  $this->post('/admin/evaluation/v2',['dataset'=>UploadedFile::fake()->createWithContent('data.csv',$this->csv()),'consent'=>1,'text'=>'PRIVATE_UNKNOWN'])->assertRedirect();
  $run=EvaluationRun::firstOrFail();$this->assertSame('amanlink-evaluation-v2',$run->report['format']);$this->assertStringNotContainsString('موعدنا',json_encode($run->report,JSON_UNESCAPED_UNICODE));
  $this->get('/admin/evaluation/'.$run->id)->assertOk()->assertSee('data-evaluation-kind="synthetic"',false)->assertSee('data-evaluation-kind="real"',false);
  $this->post('/profile/language',['locale'=>'ar'])->assertRedirect();
  $this->get('/admin/evaluation/'.$run->id)->assertOk()->assertSee('<html lang="ar" dir="rtl">',false)->assertSee('بصمة البيانات SHA-256')->assertSee('الاستدعاء (Recall)');
  Http::assertSent(fn($r)=>str_ends_with($r->url(),'/internal/evaluate-v2')&&$r['samples'][0]['kind']==='synthetic');
 }
 public function test_metadata_only_feedback_never_persists_raw_or_hash_and_needs_consent():void {
  $u=$this->user();$token=$this->capture($u);$this->actingAs($u)->post('/feedback',['feedback_payload'=>$token,'assessment'=>'correct'])->assertSessionHasErrors('consent')->assertSessionMissing('_old_input.feedback_payload');
  $this->post('/feedback',$this->values($token))->assertRedirect('/profile/feedback');$row=ScanFeedback::firstOrFail();$this->assertFalse($row->has_raw);$this->assertNull($row->raw_sample);$this->assertNull($row->raw_expires_at);
  $this->assertStringNotContainsString('PRIVATE_SYNTHETIC_MESSAGE',json_encode(DB::table('scan_feedback')->first()));$this->assertSame(['feedback.metadata'],ConsentLog::pluck('consent_type')->all());
 }
 public function test_raw_feedback_requires_separate_optin_permission_and_kind_and_is_encrypted():void {
  $u=$this->user();$token=$this->capture($u);$this->actingAs($u);
  $v=$this->values($token,true);unset($v['content_permission']);$this->post('/feedback',$v)->assertSessionHasErrors('feedback');$this->assertSame(0,ScanFeedback::count());
  $v=$this->values($token,true);unset($v['kind']);$this->post('/feedback',$v)->assertSessionHasErrors('feedback');
  $this->post('/feedback',$this->values($token,true))->assertRedirect('/profile/feedback');$row=ScanFeedback::firstOrFail();$this->assertSame('PRIVATE_SYNTHETIC_MESSAGE',$row->raw_sample['text']);
  $this->assertStringNotContainsString('PRIVATE_SYNTHETIC_MESSAGE',DB::table('scan_feedback')->value('raw_sample'));$this->assertArrayNotHasKey('raw_sample',$row->toArray());
  $this->assertSame(['feedback.metadata','feedback.sample'],ConsentLog::orderBy('id')->pluck('consent_type')->all());
  $this->post('/feedback',$this->values($token,true))->assertRedirect();$this->assertSame(1,ScanFeedback::count());
  $this->verifiedExportSession($u);$data=$this->get('/account/data/download?format=json')->assertOk()->streamedContent();$this->assertStringContainsString('"feedback"',$data);$this->assertStringNotContainsString('PRIVATE_SYNTHETIC_MESSAGE',$data);
 }
 public function test_tokens_reject_other_accounts_expiry_policy_change_and_unsupported_raw_types():void {
  $u=$this->user();$token=$this->capture($u);$other=$this->user('other-eval@example.test');$this->actingAs($other)->post('/feedback',$this->values($token))->assertSessionHasErrors('feedback');
  $this->actingAs($u)->post('/feedback',$this->values($this->capture($u,type:'qr'),true))->assertSessionHasErrors('feedback');
  $this->travel(30)->minutes();$this->post('/feedback',$this->values($token))->assertSessionHasErrors('feedback');$this->assertSame(0,ScanFeedback::count());
 }
 public function test_unavailable_feedback_has_no_invented_predicted_verdict():void {
  $u=$this->user();$v=$this->values($this->capture($u,available:false));$v['assessment']='correct';$this->actingAs($u)->post('/feedback',$v)->assertRedirect();$row=ScanFeedback::firstOrFail();$this->assertNull($row->predicted);$this->assertNull($row->expected);
 }
 public function test_withdrawal_is_owned_deletes_sample_and_records_withdrawal():void {
  $u=$this->user();$row=app(ScanFeedbackService::class)->submit($u,$this->values($this->capture($u),true));$other=$this->user('other-delete@example.test');
  $this->actingAs($other)->delete('/profile/feedback/'.$row->id,['confirm'=>1])->assertNotFound();
  $this->actingAs($u)->delete('/profile/feedback/'.$row->id,['confirm'=>1])->assertRedirect();$this->assertSame(0,ScanFeedback::count());$this->assertSame([false,false],ConsentLog::orderByDesc('id')->limit(2)->pluck('granted')->all());
 }
 public function test_admin_review_export_require_reauth_consent_and_human_label_before_export():void {
  $u=$this->user();$row=app(ScanFeedbackService::class)->submit($u,$this->values($this->capture($u),true));$this->actingAs($u)->get('/admin/evaluation/feedback')->assertForbidden();
  $admin=$this->admin();$this->actingAs($admin)->get('/admin/evaluation/feedback')->assertRedirect('/account/data');$this->verifiedExportSession($admin);
  $this->get('/admin/evaluation/feedback')->assertOk()->assertSee('PRIVATE_SYNTHETIC_MESSAGE');$this->assertStringNotContainsString('PRIVATE_SYNTHETIC_MESSAGE',$this->get('/admin/evaluation/feedback.csv')->assertOk()->streamedContent());
  $this->put('/admin/evaluation/feedback/'.$row->id,['status'=>'approved','label'=>'potential_threat','kind'=>'real','confirm'=>1])->assertRedirect();
  $csv=$this->get('/admin/evaluation/feedback.csv')->assertOk()->streamedContent();$this->assertStringContainsString('PRIVATE_SYNTHETIC_MESSAGE',$csv);$this->assertStringContainsString('potential_threat,consented_reviewed_feedback,real',$csv);
 }
 public function test_expired_samples_are_cleared_and_formula_rows_never_exported():void {
  $u=$this->user();$service=app(ScanFeedbackService::class);$row=$service->submit($u,$this->values($this->capture($u,text:'=HYPERLINK("synthetic")'),true));$admin=$this->admin();$service->review($row,$admin,['status'=>'approved','label'=>'no_warning','kind'=>'synthetic']);
  $this->actingAs($admin);$this->verifiedExportSession($admin);$csv=$this->get('/admin/evaluation/feedback.csv')->assertOk()->streamedContent();$this->assertStringNotContainsString('HYPERLINK',$csv);
  $row->update(['raw_expires_at'=>now()->subSecond()]);$this->assertSame(1,$service->prune());$this->assertNull($row->fresh()->raw_sample);$this->assertFalse($row->fresh()->has_raw);
 }
 public function test_known_secret_syntax_is_rejected_and_ui_raw_optin_is_unchecked():void {
  $u=$this->user();$this->actingAs($u)->post('/feedback',$this->values($this->capture($u,text:'Authorization: Bearer PRIVATE_CREDENTIAL'),true))->assertSessionHasErrors('feedback');
  $body=view('components.scan-feedback',['payload'=>$this->capture($u),'rawAllowed'=>true])->render();$this->assertDoesNotMatchRegularExpression('/name="store_raw"[^>]*checked/',$body);
  $this->assertSame(array_keys(require lang_path('ar/eval_lab.php')),array_keys(require lang_path('en/eval_lab.php')));
 }
 public function test_policy_change_and_suspension_reject_new_feedback_without_retention():void {
  $u=$this->user();$token=$this->capture($u);config(['legal.version'=>'changed-policy']);$this->actingAs($u)->post('/feedback',$this->values($token,true))->assertSessionHasErrors('feedback');
  $token=$this->capture($u);$u->forceFill(['is_suspended'=>true])->save();$this->post('/feedback',$this->values($token))->assertForbidden();$this->assertSame(0,ScanFeedback::count());
 }
 public function test_failed_consent_receipt_rolls_back_encrypted_sample_and_metadata():void {
  $u=$this->user();$token=$this->capture($u);
  DB::listen(function($q){if(str_contains(strtolower($q->sql),'insert into')&&str_contains($q->sql,'consent_logs'))throw new \RuntimeException('Synthetic ledger failure');});
  try{app(ScanFeedbackService::class)->submit($u,$this->values($token,true));$this->fail('Receipt failure must roll back');}catch(\RuntimeException $e){$this->assertSame('Synthetic ledger failure',$e->getMessage());}
  $this->assertSame(0,ScanFeedback::count());$this->assertSame(0,ConsentLog::count());
 }
 public function test_engine_failure_never_saves_a_fake_evaluation_and_feedback_cascades_on_account_purge():void {
  $admin=$this->admin();Http::fake(['*'=>Http::response(['text'=>'PRIVATE_ERROR_BODY'],503)]);$this->actingAs($admin)->post('/admin/evaluation/v2',['dataset'=>UploadedFile::fake()->createWithContent('data.csv',$this->csv()),'consent'=>1])->assertRedirect()->assertSessionHas('error');$this->assertSame(0,EvaluationRun::count());
  $u=$this->user();app(ScanFeedbackService::class)->submit($u,$this->values($this->capture($u),true));$u->forceDelete();$this->assertSame(0,ScanFeedback::count());
 }
}
