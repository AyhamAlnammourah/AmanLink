<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->enum('experience_level', ['normal', 'expert'])->default('normal');
            $table->timestamp('experience_level_chosen_at')->nullable();
        });
    }
    public function down(): void
    {
        Schema::table('users', fn (Blueprint $table) => $table->dropColumn(['experience_level', 'experience_level_chosen_at']));
    }
};
