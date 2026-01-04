<script setup>
import { ref, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useToast } from 'primevue/usetoast';
import { AuthorService } from '@/client';

const route = useRoute();
const router = useRouter();
const toast = useToast();
const author = ref(null);
const loading = ref(false);
const saving = ref({});

onMounted(async () => {
    loading.value = true;
    try {
        const authorId = route.params.id;
        if (authorId) {
            author.value = await AuthorService.readAuthor({ authorId });
        }
    } catch (e) {
        console.error(e);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load author profile', life: 3000 });
    } finally {
        loading.value = false;
    }
});

function formatDateTime(dateString) {
    if (!dateString) return '';
    return new Date(dateString).toLocaleString();
}

const fieldGroups = [
    {
        title: 'Basic Info',
        icon: 'pi pi-id-card',
        fields: ['affiliation']
    },
    {
        title: 'Organization',
        icon: 'pi pi-building',
        fields: ['organization', 'company', 'department', 'school']
    },
    {
        title: 'Contact',
        icon: 'pi pi-envelope',
        fields: ['email', 'phone']
    },
    {
        title: 'Social Media',
        icon: 'pi pi-share-alt',
        fields: [
            'homepage', 'facebook', 'instagram', 'youtube', 'whatsapp', 'tiktok', 
            'twitter', 'linkedin', 'telegram', 'snapchat', 'reddit', 'wechat', 
            'qq', 'weibo', 'xiaohongshu', 'zhihu', 'bilibili'
        ]
    },
    {
        title: 'Code & Repositories',
        icon: 'pi pi-github',
        fields: ['github', 'gitlab', 'gitee', 'csdn']
    }
];

function getFieldLabel(field) {
    return field.charAt(0).toUpperCase() + field.slice(1).replace(/_/g, ' ');
}

function isUrl(value) {
    return typeof value === 'string' && (value.startsWith('http://') || value.startsWith('https://'));
}

function openUrl(url) {
    if (url) window.open(url, '_blank');
}

function goBack() {
    if (window.opener) {
        window.close();
    } else {
        router.push('/pages/search');
    }
}

async function updateField(field) {
    if (!author.value) return;
    
    const value = author.value[field];
    saving.value[field] = true;
    
    try {
        await AuthorService.updateAuthor({
            authorId: author.value.id,
            requestBody: { [field]: value }
        });
        toast.add({ severity: 'success', summary: 'Saved', detail: `${getFieldLabel(field)} updated`, life: 2000 });
    } catch (e) {
        console.error(e);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to save changes', life: 3000 });
    } finally {
        saving.value[field] = false;
    }
}
</script>

<template>
    <div class="min-h-screen bg-gray-50 py-10 px-4">
        <Toast />
        <div class="max-w-6xl mx-auto">
            <div class="mb-4">
                <Button label="Back to Search Results" icon="pi pi-arrow-left" text @click="goBack" />
            </div>
            
            <div v-if="loading" class="flex justify-center p-10">
                <i class="pi pi-spin pi-spinner text-4xl text-primary"></i>
            </div>
            
            <div v-else-if="author" class="space-y-6">
                <!-- Header Card -->
                <div class="bg-white p-8 rounded-xl shadow-sm border border-gray-100">
                    <div class="flex flex-col md:flex-row items-start md:items-center gap-6">
                        <div class="w-24 h-24 rounded-full bg-primary/10 flex items-center justify-center text-4xl font-bold text-primary shrink-0">
                            {{ author.name ? author.name.charAt(0).toUpperCase() : '?' }}
                        </div>
                        <div class="flex-1 w-full">
                            <label class="text-sm text-gray-500 font-medium mb-1 block">Name</label>
                            <div class="text-2xl font-bold text-gray-900 w-full py-2">
                                {{ author.name }}
                            </div>
                            <div class="flex gap-4 mt-3 text-sm text-gray-500">
                                <span>Created: {{ formatDateTime(author.created_at) }}</span>
                                <span>Updated: {{ formatDateTime(author.updated_at) }}</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Info Groups -->
                <div class="flex flex-col gap-6">
                    <div v-for="group in fieldGroups" :key="group.title" class="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
                        <div class="flex items-center gap-2 mb-6 pb-2 border-b border-gray-100">
                            <i :class="[group.icon, 'text-primary text-xl']"></i>
                            <h2 class="text-lg font-bold text-gray-800">{{ group.title }}</h2>
                        </div>
                        
                        <div class="grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-5">
                            <div v-for="field in group.fields" :key="field" class="grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-4 items-center">
                                <label class="sm:col-span-3 text-sm font-medium text-gray-600">{{ getFieldLabel(field) }}</label>
                                <div class="sm:col-span-9">
                                    <div class="p-inputgroup">
                                        <InputText 
                                            v-model="author[field]" 
                                            :placeholder="getFieldLabel(field)" 
                                            @change="updateField(field)"
                                            class="w-full"
                                        />
                                        <Button 
                                            v-if="isUrl(author[field])" 
                                            icon="pi pi-external-link" 
                                            @click="openUrl(author[field])" 
                                            severity="secondary" 
                                            text
                                            v-tooltip="'Open Link'"
                                        />
                                        <span v-if="saving[field]" class="p-inputgroup-addon bg-transparent border-0">
                                            <i class="pi pi-spin pi-spinner text-primary"></i>
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div v-else class="text-center py-20 text-gray-500">
                <i class="pi pi-user-minus text-4xl mb-4"></i>
                <p class="text-xl">Author not found</p>
            </div>
        </div>
        <ScrollTop />
    </div>
</template>
