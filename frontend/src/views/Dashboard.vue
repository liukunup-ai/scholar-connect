<script setup>
import StatsWidget from '@/components/dashboard/StatsWidget.vue';
import CategoryDistributionWidget from '@/components/dashboard/CategoryDistributionWidget.vue';
import PaperGrowthWidget from '@/components/dashboard/PaperGrowthWidget.vue';
</script>

<template>
    <div class="grid grid-cols-12 gap-8">
        <StatsWidget />
        
        <div class="col-span-12 xl:col-span-6">
            <PaperGrowthWidget />
        </div>
        <div class="col-span-12 xl:col-span-6">
            <CategoryDistributionWidget />
        </div>
    </div>
</template>


