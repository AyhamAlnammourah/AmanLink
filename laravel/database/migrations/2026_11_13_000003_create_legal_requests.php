<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
    public function up(): void {
        Schema::table('users', function (Blueprint $table) {
            $table->string('legal_version', 40)->nullable();
            $table->timestamp('legal_accepted_at')->nullable();
        });
        Schema::create('legal_requests', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->nullable()->constrained()->cascadeOnDelete();
            $table->string('kind', 20);
            $table->string('category', 40);
            $table->string('status', 20)->default('pending');
            $table->string('locale', 2);
            $table->timestamp('due_at');
            $table->timestamp('closed_at')->nullable()->index();
            $table->timestamps();
        });
    }
    public function down(): void {
        Schema::dropIfExists('legal_requests');
        Schema::table('users', fn (Blueprint $table) => $table->dropColumn(['legal_version','legal_accepted_at']));
    }
};
