<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
 public function up():void {Schema::create('scan_feedback',function(Blueprint $t){
  $t->id();$t->foreignId('user_id')->constrained()->cascadeOnDelete();$t->uuid('capture_id')->unique();
  $t->string('scan_type',20);$t->string('predicted',30)->nullable();$t->string('availability',20);$t->string('assessment',20);$t->string('expected',30)->nullable();$t->string('language',10);
  $t->string('policy_version',40);$t->string('rules_sha256',64)->nullable();$t->boolean('has_raw')->default(false);$t->text('raw_sample')->nullable();$t->timestamp('raw_expires_at')->nullable()->index();
  $t->string('kind',12)->nullable();$t->string('review_status',16)->default('pending');$t->string('review_label',30)->nullable();$t->foreignId('reviewed_by')->nullable()->constrained('users')->nullOnDelete();$t->timestamp('reviewed_at')->nullable();$t->timestamps();
 });}
 public function down():void{Schema::dropIfExists('scan_feedback');}
};
