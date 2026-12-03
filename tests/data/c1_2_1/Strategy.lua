-- 由 sintef/vrptw/convert_sintef_vrptw.py 生成。
-- 只做 KNN 构造并快照：测试用例不依赖 ALNS 的随机迭代，求解快且可复现。
function solve()
    construct_knn({ neighbor_count = 8 })
    alns({ worker_count = 4,
           max_iter = 200,
           max_sub_iter = 20,
           max_unimproved_iter = 500,
           print_operator_statistics = true,
           max_stagnate_iter = 5,
           operator_weight_update_interval_iter = 5,
           local_search = {
               max_evaluated = 0,
               improvement = "best",
               knn_neighbor_count = 0,
           }
    })

    local_search({ improvement = "best" })
end
