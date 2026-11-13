<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
 public function up():void { Schema::create('consent_logs',function(Blueprint $t){
  $t->id();$t->foreignId('user_id')->constrained()->cascadeOnDelete();
  $t->string('consent_type',80);$t->string('policy_version',40);$t->boolean('granted');$t->timestamp('recorded_at');
  $t->index(['user_id','recorded_at']);
 }); }
 public function down():void {Schema::dropIfExists('consent_logs');}
};
