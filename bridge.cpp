#include "llama.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

static llama_model *model;
static llama_context *ctx;
static const llama_vocab *vocab;

extern "C" __declspec(dllexport) int start_model(const char *path, int threads) {
    llama_backend_init();
    auto mp = llama_model_default_params();
    // Microsoft's I2_S export omits the Llama 3 pre-tokenizer metadata.
    llama_model_kv_override overrides[2]{};
    overrides[0].tag=LLAMA_KV_OVERRIDE_TYPE_STR;
    strcpy(overrides[0].key,"tokenizer.ggml.pre");
    strcpy(overrides[0].val_str,"llama-bpe");
    mp.kv_overrides=overrides;
    mp.n_gpu_layers = 0;
    model = llama_model_load_from_file(path, mp);
    if (!model) return 1;
    vocab = llama_model_get_vocab(model);
    auto cp = llama_context_default_params();
    cp.n_ctx = 2048;
    cp.n_threads = cp.n_threads_batch = threads;
    ctx = llama_init_from_model(model, cp);
    return ctx ? 0 : 2;
}

// Single caller. For a choice, mask the vocabulary to exactly A..last ID.
// For conversation, decode freely until EOS or the reply limit.
extern "C" __declspec(dllexport) int generate(const char *text, int choices, char *out, int capacity) {
    std::vector<llama_token> ids(1980);
    int n = llama_tokenize(vocab, text, strlen(text), ids.data(), ids.size()-16, true, false);
    if (n <= 0) return 1;
    const char *suffix="<|eot_id|>Assistant:";
    int added=llama_tokenize(vocab,suffix,strlen(suffix),ids.data()+n,16,false,true);
    if (added<=0) return 1;
    n+=added;
    static std::vector<llama_token> previous;
    int prefix=0;
    while (prefix<n-1 && prefix<int(previous.size()) && ids[prefix]==previous[prefix]) ++prefix;
    auto memory=llama_get_memory(ctx);
    if (!prefix || !llama_memory_seq_rm(memory,-1,prefix,-1)) {
        llama_memory_clear(memory,false);
        prefix=0;
    }
    previous.clear();
    for (int pos=prefix; pos<n; pos+=256)
        if (llama_decode(ctx, llama_batch_get_one(ids.data()+pos, std::min(256,n-pos)))) return 2;
    previous.assign(ids.begin(),ids.begin()+n);
    std::string answer;
    std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)> sampler(nullptr, llama_sampler_free);
    if (!choices) {
        sampler.reset(llama_sampler_chain_init(llama_sampler_chain_default_params()));
        llama_sampler_chain_add(sampler.get(),llama_sampler_init_penalties(48,1.15f,0.1f,0.0f));
        llama_sampler_chain_add(sampler.get(),llama_sampler_init_top_k(40));
        llama_sampler_chain_add(sampler.get(),llama_sampler_init_top_p(0.92f,1));
        llama_sampler_chain_add(sampler.get(),llama_sampler_init_temp(0.78f));
        llama_sampler_chain_add(sampler.get(),llama_sampler_init_dist(LLAMA_DEFAULT_SEED));
    }
    for (int i=0; i<48; ++i) {
        float *logits = llama_get_logits_ith(ctx, -1);
        if (!logits) return 3;
        if (choices) {
            float best = -INFINITY;
            for (char c='A'; c<'A'+choices; ++c) {
                llama_token id;
                if (llama_tokenize(vocab, &c, 1, &id, 1, false, false)!=1) return 4;
                if (std::isfinite(logits[id]) && logits[id]>best) {
                    best=logits[id];
                    answer=c;
                }
            }
            break;
        }
        llama_token token=llama_sampler_sample(sampler.get(),ctx,-1);
        if (llama_vocab_is_eog(vocab,token) || token==ids[n-added]) break;
        char part[512];
        int len=llama_token_to_piece(vocab,token,part,sizeof(part),0,false);
        if (len<0) return 5;
        answer.append(part,len);
        if (answer.size()>5 && answer.find_first_of(".!?\n")!=std::string::npos) break;
        if (i==47) break;
        if (llama_decode(ctx,llama_batch_get_one(&token,1))) return 6;
    }
    if (answer.size()>=size_t(capacity)) return 7;
    memcpy(out,answer.c_str(),answer.size()+1);
    return 0;
}
