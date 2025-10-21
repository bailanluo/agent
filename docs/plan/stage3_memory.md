<!-- 90c32e13-49d1-4cd5-9cf1-f3e9501d71fc d7aeb735-3b1f-479c-a27f-bc2df3aa0439 -->
# 阶段3：分层记忆管理系统 - 完整版实施计划

## 总体目标

构建生产级的分层记忆管理系统，实现智能记忆分类、语义检索、知识积累和经验复用，与现有Agent系统深度集成。

## 技术栈

- **向量化**: `sentence-transformers` (paraphrase-multilingual-MiniLM-L12-v2)
- **向量库**: `faiss-cpu` (高性能向量检索)
- **图谱操作**: `networkx` (图结构管理)
- **持久化**: FAISS索引文件 + MySQL元数据

## 子阶段3.1：基础记忆系统 (核心功能)

### 目标

实现短期/长期记忆管理、记忆分类、重要性评分和基础检索功能。

### 任务清单

#### 1. 创建记忆核心模块结构

```
app/core/memory/
├── __init__.py
├── memory_manager.py        # 记忆管理器主类
├── memory_classifier.py     # 记忆分类器（短期/长期/情景/语义）
├── importance_scorer.py     # 重要性评分器
├── memory_compressor.py     # 记忆压缩器（摘要生成）
└── forgetting_mechanism.py  # 遗忘机制（时间衰减）
```

**文件说明**:

- `memory_manager.py`: 统一入口，协调各个子模块
- `memory_classifier.py`: 使用LLM或规则判断记忆类型
- `importance_scorer.py`: 基于多维度计算重要性（0-1分数）
- `memory_compressor.py`: LLM驱动的记忆摘要和压缩
- `forgetting_mechanism.py`: 实现Ebbinghaus遗忘曲线

#### 2. 实现记忆管理器 (memory_manager.py)

```python
class MemoryManager:
    """
    记忆管理器主类
    
    功能:
    - 记忆的添加、检索、更新、删除
    - 自动分类和评分
    - 短期记忆到长期记忆的升级
    - 记忆的压缩和遗忘
    """
    
    def __init__(self, db: Session, llm: BaseLLM):
        self.db = db
        self.llm = llm
        self.memory_dao = MemoryDAO(db)
        self.classifier = MemoryClassifier(llm)
        self.scorer = ImportanceScorer(llm)
        self.compressor = MemoryCompressor(llm)
        self.forgetting = ForgettingMechanism()
    
    async def add_memory(
        self, 
        conversation_id: int,
        content: str,
        memory_type: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> MemoryStore
    
    async def get_relevant_memories(
        self,
        conversation_id: int,
        query: str,
        memory_types: Optional[List[str]] = None,
        limit: int = 5
    ) -> List[MemoryStore]
    
    async def upgrade_to_long_term(
        self,
        short_term_memories: List[MemoryStore]
    ) -> List[MemoryStore]
    
    async def compress_memories(
        self,
        memories: List[MemoryStore]
    ) -> MemoryStore
    
    async def apply_forgetting(
        self,
        conversation_id: int
    ) -> Dict[str, Any]
```

#### 3. 实现记忆分类器 (memory_classifier.py)

```python
class MemoryClassifier:
    """
    记忆分类器
    
    分类标准:
    - short_term: 会话内临时信息
    - long_term: 重要的跨会话信息
    - episodic: 具体事件记录
    - semantic: 抽象知识和概念
    """
    
    async def classify_memory(
        self,
        content: str,
        context: Optional[Dict] = None
    ) -> str
    
    async def batch_classify(
        self,
        contents: List[str]
    ) -> List[str]
```

#### 4. 实现重要性评分器 (importance_scorer.py)

```python
class ImportanceScorer:
    """
    重要性评分器
    
    评分维度:
    - 信息新颖性（是否是新知识）
    - 情感强度（用户情绪反应）
    - 任务相关性（与当前任务的关联）
    - 引用频率（被访问的次数）
    - 时间因素（最近的信息权重高）
    """
    
    async def score_memory(
        self,
        memory: MemoryStore,
        context: Optional[Dict] = None
    ) -> float
    
    def calculate_decay_score(
        self,
        original_score: float,
        created_at: datetime,
        access_count: int
    ) -> float
```

#### 5. 实现记忆压缩器 (memory_compressor.py)

```python
class MemoryCompressor:
    """
    记忆压缩器
    
    压缩策略:
    - 相似记忆合并
    - LLM驱动的摘要生成
    - 关键信息提取
    - 冗余信息去除
    """
    
    async def compress_memories(
        self,
        memories: List[MemoryStore],
        compression_ratio: float = 0.5
    ) -> MemoryStore
    
    async def extract_key_information(
        self,
        content: str
    ) -> Dict[str, Any]
```

#### 6. 实现遗忘机制 (forgetting_mechanism.py)

```python
class ForgettingMechanism:
    """
    遗忘机制
    
    基于Ebbinghaus遗忘曲线:
    - 时间衰减：随时间降低重要性
    - 访问强化：被访问的记忆重要性提升
    - 主动遗忘：低价值记忆自动删除或归档
    """
    
    def calculate_retention_score(
        self,
        memory: MemoryStore,
        current_time: datetime
    ) -> float
    
    async def apply_forgetting(
        self,
        memories: List[MemoryStore],
        threshold: float = 0.3
    ) -> Dict[str, Any]
    
    def should_forget(
        self,
        memory: MemoryStore,
        retention_score: float
    ) -> bool
```

#### 7. 创建记忆服务层 (services/memory_service.py)

```python
class MemoryService:
    """
    记忆服务层
    
    业务逻辑封装:
    - 记忆的CRUD操作
    - 记忆的智能管理
    - 与Agent系统的集成
    """
    
    def __init__(
        self,
        db: Session,
        llm: BaseLLM,
        memory_manager: MemoryManager
    ):
        self.db = db
        self.llm = llm
        self.memory_manager = memory_manager
    
    async def save_conversation_memory(
        self,
        conversation_id: int,
        messages: List[Dict]
    ) -> List[MemoryStore]
    
    async def get_context_memories(
        self,
        conversation_id: int,
        query: str,
        max_tokens: int = 2000
    ) -> str
    
    async def maintain_memories(
        self,
        conversation_id: int
    ) -> Dict[str, Any]
```

#### 8. 更新ContextBuilder集成记忆系统

修改 `app/core/memory/context_builder.py`:

```python
class ContextBuilder:
    def __init__(self, db: Session, memory_service: MemoryService):
        self.db = db
        self.memory_service = memory_service
    
    async def build_context(
        self,
        conversation_id: int,
        user_id: int,
        include_memories: bool = True,
        max_history: int = 10
    ) -> List[MessageSend]:
        # 获取历史消息
        messages = await self._get_history_messages(...)
        
        # 获取相关记忆（如果启用）
        if include_memories:
            relevant_memories = await self.memory_service.get_context_memories(
                conversation_id=conversation_id,
                query=messages[-1].content if messages else "",
                max_tokens=2000
            )
            # 将记忆作为系统消息插入
            if relevant_memories:
                messages.insert(0, MessageSend(
                    role="system",
                    content=f"相关历史记忆:\n{relevant_memories}"
                ))
        
        return messages
```

#### 9. 编写子阶段3.1测试

创建 `tests/unit/test_memory_basic.py`:

- 记忆分类测试
- 重要性评分测试
- 记忆压缩测试
- 遗忘机制测试

创建 `tests/integration/test_memory_integration.py`:

- 记忆管理器集成测试
- 与ContextBuilder集成测试
- 端到端记忆流程测试

#### 10. 创建子阶段3.1演示脚本

创建 `scripts/demo_stage3_1.py`:

- 演示记忆的添加和分类
- 演示重要性评分
- 演示记忆压缩
- 演示遗忘机制

---

## 子阶段3.2：向量检索系统 (智能检索)

### 目标

实现基于FAISS的向量检索、语义搜索和混合检索策略。

### 任务清单

#### 1. 创建向量化模块结构

```
app/core/embedding/
├── __init__.py
├── embedding_service.py     # 向量化服务抽象
├── sentence_transformer.py  # SentenceTransformer实现
└── embedding_cache.py       # 向量缓存

app/core/vectordb/
├── __init__.py
├── base_store.py            # 向量存储基类
├── memory_vector_store.py   # 记忆向量存储
└── persistence/
    ├── __init__.py
    ├── faiss_persister.py   # FAISS持久化
    └── metadata_manager.py  # 元数据管理
```

#### 2. 实现向量化服务 (embedding_service.py)

```python
class EmbeddingService:
    """
    向量化服务抽象基类
    """
    @abstractmethod
    async def embed_text(self, text: str) -> np.ndarray:
        pass
    
    @abstractmethod
    async def embed_batch(self, texts: List[str]) -> np.ndarray:
        pass

class SentenceTransformerEmbedding(EmbeddingService):
    """
    基于SentenceTransformer的向量化实现
    
    模型: paraphrase-multilingual-MiniLM-L12-v2
    维度: 384
    支持: 多语言
    """
    
    def __init__(self, model_name: str, cache_dir: str):
        self.model = SentenceTransformer(model_name)
        self.cache = EmbeddingCache(cache_dir)
        self.dimension = self.model.get_sentence_embedding_dimension()
    
    async def embed_text(self, text: str) -> np.ndarray:
        # 检查缓存
        cached = await self.cache.get(text)
        if cached is not None:
            return cached
        
        # 生成向量
        embedding = self.model.encode(text, convert_to_numpy=True)
        
        # 缓存结果
        await self.cache.set(text, embedding)
        
        return embedding
```

#### 3. 实现FAISS向量存储 (memory_vector_store.py)

```python
class MemoryVectorStore:
    """
    记忆向量存储
    
    特性:
    - 分层索引（短期/长期）
    - 增量更新
    - 持久化支持
    - 时间衰减检索
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        persist_dir: str
    ):
        self.embedding_service = embedding_service
        self.persist_dir = persist_dir
        
        # 创建FAISS索引
        dimension = embedding_service.dimension
        self.short_term_index = faiss.IndexFlatIP(dimension)
        self.long_term_index = faiss.IndexIVFFlat(
            faiss.IndexFlatIP(dimension),
            dimension,
            100  # nlist
        )
        
        self.metadata_manager = MetadataManager(persist_dir)
        self.persister = FAISSPersister(persist_dir)
        
        # 加载已存在的索引
        self._load_indices()
    
    async def add_memory(
        self,
        memory_id: int,
        content: str,
        memory_type: str,
        metadata: Dict[str, Any]
    ):
        # 向量化
        vector = await self.embedding_service.embed_text(content)
        vector = vector.reshape(1, -1)
        
        # 添加到对应索引
        if memory_type == "short_term":
            self.short_term_index.add(vector)
        else:
            self.long_term_index.add(vector)
        
        # 保存元数据
        await self.metadata_manager.add(
            memory_id=memory_id,
            memory_type=memory_type,
            metadata=metadata
        )
        
        # 定期持久化
        if self._should_persist():
            await self.save()
    
    async def search(
        self,
        query: str,
        memory_type: Optional[str] = None,
        top_k: int = 5,
        time_decay: bool = True
    ) -> List[Tuple[int, float]]:
        # 向量化查询
        query_vector = await self.embedding_service.embed_text(query)
        query_vector = query_vector.reshape(1, -1)
        
        # 选择索引
        if memory_type == "short_term":
            indices = [self.short_term_index]
        elif memory_type == "long_term":
            indices = [self.long_term_index]
        else:
            indices = [self.short_term_index, self.long_term_index]
        
        # 检索
        all_results = []
        for index in indices:
            distances, ids = index.search(query_vector, top_k * 2)
            results = list(zip(ids[0], distances[0]))
            all_results.extend(results)
        
        # 时间衰减调整
        if time_decay:
            all_results = await self._apply_time_decay(all_results)
        
        # 排序并返回Top-K
        all_results.sort(key=lambda x: x[1], reverse=True)
        return all_results[:top_k]
    
    async def save(self):
        """持久化索引"""
        await self.persister.save_index(
            "short_term",
            self.short_term_index
        )
        await self.persister.save_index(
            "long_term",
            self.long_term_index
        )
        await self.metadata_manager.save()
```

#### 4. 实现FAISS持久化 (faiss_persister.py)

```python
class FAISSPersister:
    """
    FAISS索引持久化管理
    """
    
    def __init__(self, persist_dir: str):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
    
    async def save_index(
        self,
        index_name: str,
        index: faiss.Index
    ):
        index_path = self.persist_dir / f"{index_name}.faiss"
        faiss.write_index(index, str(index_path))
        logger.info(f"FAISS索引已保存: {index_path}")
    
    async def load_index(
        self,
        index_name: str
    ) -> Optional[faiss.Index]:
        index_path = self.persist_dir / f"{index_name}.faiss"
        if not index_path.exists():
            return None
        
        index = faiss.read_index(str(index_path))
        logger.info(f"FAISS索引已加载: {index_path}")
        return index
```

#### 5. 更新MemoryManager集成向量检索

修改 `app/core/memory/memory_manager.py`:

```python
class MemoryManager:
    def __init__(
        self,
        db: Session,
        llm: BaseLLM,
        vector_store: MemoryVectorStore
    ):
        # ... 原有初始化 ...
        self.vector_store = vector_store
    
    async def add_memory(
        self,
        conversation_id: int,
        content: str,
        memory_type: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> MemoryStore:
        # ... 原有逻辑 ...
        
        # 添加到向量存储
        await self.vector_store.add_memory(
            memory_id=memory.id,
            content=content,
            memory_type=memory.memory_type,
            metadata=metadata or {}
        )
        
        return memory
    
    async def semantic_search(
        self,
        conversation_id: int,
        query: str,
        memory_types: Optional[List[str]] = None,
        limit: int = 5
    ) -> List[MemoryStore]:
        """语义搜索记忆"""
        # 向量检索
        vector_results = await self.vector_store.search(
            query=query,
            memory_type=memory_types[0] if memory_types else None,
            top_k=limit
        )
        
        # 获取完整记忆对象
        memory_ids = [r[0] for r in vector_results]
        memories = self.memory_dao.get_by_ids(memory_ids)
        
        # 按相似度排序
        id_to_memory = {m.id: m for m in memories}
        sorted_memories = [
            id_to_memory[mid] 
            for mid, _ in vector_results 
            if mid in id_to_memory
        ]
        
        return sorted_memories
```

#### 6. 实现混合检索策略

创建 `app/core/memory/hybrid_retriever.py`:

```python
class HybridRetriever:
    """
    混合检索器
    
    结合:
    - 向量检索（语义相似度）
    - 关键词检索（精确匹配）
    - 时间过滤（最近优先）
    - 重要性排序（高分优先）
    """
    
    async def retrieve(
        self,
        query: str,
        conversation_id: int,
        strategy: str = "hybrid",
        limit: int = 5
    ) -> List[MemoryStore]:
        if strategy == "vector":
            return await self._vector_retrieve(query, conversation_id, limit)
        elif strategy == "keyword":
            return await self._keyword_retrieve(query, conversation_id, limit)
        elif strategy == "hybrid":
            return await self._hybrid_retrieve(query, conversation_id, limit)
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
    
    async def _hybrid_retrieve(
        self,
        query: str,
        conversation_id: int,
        limit: int
    ) -> List[MemoryStore]:
        # 向量检索
        vector_results = await self.vector_store.search(query, top_k=limit * 2)
        
        # 关键词检索
        keyword_results = self.memory_dao.search_by_content(
            conversation_id=conversation_id,
            keywords=self._extract_keywords(query),
            limit=limit * 2
        )
        
        # 合并并重新排序
        all_memories = self._merge_results(vector_results, keyword_results)
        ranked_memories = self._rerank(all_memories, query)
        
        return ranked_memories[:limit]
```

#### 7. 编写子阶段3.2测试

创建 `tests/unit/test_vector_retrieval.py`:

- 向量化服务测试
- FAISS索引测试
- 持久化测试

创建 `tests/integration/test_semantic_search.py`:

- 语义搜索集成测试
- 混合检索测试

#### 8. 创建子阶段3.2演示脚本

创建 `scripts/demo_stage3_2.py`:

- 演示向量化和索引构建
- 演示语义搜索
- 演示混合检索
- 演示持久化和加载

---

## 子阶段3.3：知识图谱系统 (知识积累)

### 目标

实现知识图谱构建、记忆到知识的升级、图谱推理和经验复用。

### 任务清单

#### 1. 创建知识图谱模块结构

```
app/core/knowledge/
├── __init__.py
├── knowledge_graph_manager.py  # 图谱管理器
├── entity_extractor.py         # 实体提取器
├── relation_extractor.py       # 关系提取器
├── graph_builder.py            # 图谱构建器
├── graph_reasoner.py           # 图谱推理器
└── memory_upgrader.py          # 记忆升级器
```

#### 2. 实现实体提取器 (entity_extractor.py)

```python
class EntityExtractor:
    """
    实体提取器
    
    从文本中提取实体:
    - 使用LLM识别实体
    - 实体类型分类
    - 实体属性提取
    """
    
    async def extract_entities(
        self,
        text: str,
        entity_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        prompt = f"""
        从以下文本中提取实体，返回JSON格式：
        
        文本: {text}
        
        实体类型: {entity_types or "person, product, concept, event"}
        
        返回格式:
        [
            {{
                "name": "实体名称",
                "type": "实体类型",
                "properties": {{"属性名": "属性值"}}
            }}
        ]
        """
        
        response = await self.llm.achat(prompt)
        entities = json.loads(response)
        return entities
```

#### 3. 实现关系提取器 (relation_extractor.py)

```python
class RelationExtractor:
    """
    关系提取器
    
    从文本中提取实体间关系:
    - 识别关系类型
    - 提取关系属性
    - 计算关系强度
    """
    
    async def extract_relations(
        self,
        text: str,
        entities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        prompt = f"""
        从以下文本中提取实体间的关系：
        
        文本: {text}
        实体: {entities}
        
        返回格式:
        [
            {{
                "from_entity": "实体1",
                "to_entity": "实体2",
                "relation_type": "关系类型",
                "properties": {{"属性名": "属性值"}},
                "strength": 0.8
            }}
        ]
        """
        
        response = await self.llm.achat(prompt)
        relations = json.loads(response)
        return relations
```

#### 4. 实现知识图谱管理器 (knowledge_graph_manager.py)

```python
class KnowledgeGraphManager:
    """
    知识图谱管理器
    
    功能:
    - 图谱的构建和维护
    - 实体和关系的CRUD
    - 图谱查询和推理
    - 可视化支持
    """
    
    def __init__(
        self,
        db: Session,
        llm: BaseLLM,
        knowledge_dao: KnowledgeDAO
    ):
        self.db = db
        self.llm = llm
        self.knowledge_dao = knowledge_dao
        self.entity_extractor = EntityExtractor(llm)
        self.relation_extractor = RelationExtractor(llm)
        self.graph = nx.DiGraph()  # NetworkX图
    
    async def build_from_memories(
        self,
        memories: List[MemoryStore],
        user_id: int
    ) -> Dict[str, Any]:
        """从记忆构建知识图谱"""
        entities_created = 0
        relations_created = 0
        
        for memory in memories:
            # 提取实体
            entities = await self.entity_extractor.extract_entities(
                memory.content
            )
            
            # 保存实体到数据库
            for entity_data in entities:
                entity = await self._create_or_update_entity(
                    user_id=user_id,
                    entity_type=entity_data["type"],
                    entity_name=entity_data["name"],
                    properties=entity_data.get("properties", {})
                )
                entities_created += 1
            
            # 提取关系
            if len(entities) >= 2:
                relations = await self.relation_extractor.extract_relations(
                    text=memory.content,
                    entities=entities
                )
                
                # 保存关系到数据库
                for relation_data in relations:
                    relation = await self._create_relation(
                        user_id=user_id,
                        **relation_data
                    )
                    relations_created += 1
        
        return {
            "entities_created": entities_created,
            "relations_created": relations_created
        }
    
    async def query_graph(
        self,
        user_id: int,
        entity_name: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """查询知识图谱"""
        # 从数据库加载子图
        subgraph = await self._load_subgraph(user_id, entity_name, depth)
        
        return {
            "center_entity": entity_name,
            "nodes": list(subgraph.nodes()),
            "edges": list(subgraph.edges(data=True)),
            "depth": depth
        }
```

#### 5. 实现记忆升级器 (memory_upgrader.py)

```python
class MemoryUpgrader:
    """
    记忆升级器
    
    将高质量记忆升级为知识:
    - 重要性阈值判断
    - 信息提炼和结构化
    - 知识图谱整合
    """
    
    async def upgrade_memories_to_knowledge(
        self,
        memories: List[MemoryStore],
        user_id: int,
        importance_threshold: float = 0.7
    ) -> Dict[str, Any]:
        # 筛选高质量记忆
        high_quality_memories = [
            m for m in memories
            if m.importance_score >= importance_threshold
        ]
        
        if not high_quality_memories:
            return {"upgraded": 0}
        
        # 构建知识图谱
        result = await self.knowledge_graph_manager.build_from_memories(
            memories=high_quality_memories,
            user_id=user_id
        )
        
        # 标记记忆已升级
        for memory in high_quality_memories:
            memory.memory_metadata = memory.memory_metadata or {}
            memory.memory_metadata["upgraded_to_knowledge"] = True
            self.memory_dao.update(memory)
        
        return result
```

#### 6. 实现图谱推理器 (graph_reasoner.py)

```python
class GraphReasoner:
    """
    图谱推理器
    
    基于图谱进行推理:
    - 路径查询（A到B的路径）
    - 社区发现（相关实体聚类）
    - 关系推断（隐含关系发现）
    - 知识补全（缺失关系预测）
    """
    
    def find_path(
        self,
        graph: nx.DiGraph,
        start_entity: str,
        end_entity: str,
        max_length: int = 3
    ) -> List[List[str]]:
        """查找两个实体间的路径"""
        try:
            paths = list(nx.all_simple_paths(
                graph,
                start_entity,
                end_entity,
                cutoff=max_length
            ))
            return paths
        except nx.NodeNotFound:
            return []
    
    def find_related_entities(
        self,
        graph: nx.DiGraph,
        entity: str,
        depth: int = 2
    ) -> List[str]:
        """查找相关实体"""
        if entity not in graph:
            return []
        
        related = set()
        current_level = {entity}
        
        for _ in range(depth):
            next_level = set()
            for node in current_level:
                # 添加邻居
                neighbors = list(graph.successors(node)) + list(graph.predecessors(node))
                next_level.update(neighbors)
            related.update(next_level)
            current_level = next_level
        
        related.discard(entity)
        return list(related)
```

#### 7. 创建知识服务层 (services/knowledge_service.py)

```python
class KnowledgeService:
    """
    知识服务层
    
    提供知识图谱相关的业务逻辑
    """
    
    async def build_user_knowledge_graph(
        self,
        user_id: int,
        conversation_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """构建用户知识图谱"""
        # 获取用户的高质量记忆
        if conversation_id:
            memories = self.memory_dao.get_by_conversation(conversation_id)
        else:
            memories = self.memory_dao.get_by_user(user_id)
        
        # 筛选高质量记忆
        high_quality = [m for m in memories if m.importance_score >= 0.7]
        
        # 构建图谱
        result = await self.kg_manager.build_from_memories(
            memories=high_quality,
            user_id=user_id
        )
        
        return result
    
    async def get_relevant_knowledge(
        self,
        user_id: int,
        query: str,
        max_entities: int = 5
    ) -> Dict[str, Any]:
        """获取相关知识"""
        # 从查询中提取关键实体
        entities = await self.entity_extractor.extract_entities(query)
        
        # 查询每个实体的知识子图
        knowledge = {}
        for entity in entities[:max_entities]:
            subgraph = await self.kg_manager.query_graph(
                user_id=user_id,
                entity_name=entity["name"],
                depth=2
            )
            knowledge[entity["name"]] = subgraph
        
        return knowledge
```

#### 8. 集成到现有Agent系统

修改 `app/core/agent/planner_agent.py` 和 `app/core/agent/executor_agent.py`:

```python
class PlannerAgent(BaseAgent):
    def __init__(
        self,
        # ... 原有参数 ...
        memory_service: MemoryService,
        knowledge_service: KnowledgeService
    ):
        # ... 原有初始化 ...
        self.memory_service = memory_service
        self.knowledge_service = knowledge_service
    
    async def plan_and_execute(
        self,
        request: str,
        conversation_id: int,
        user_id: int
    ) -> PlanExecutionResult:
        # 1. 获取相关记忆
        relevant_memories = await self.memory_service.get_context_memories(
            conversation_id=conversation_id,
            query=request
        )
        
        # 2. 获取相关知识
        relevant_knowledge = await self.knowledge_service.get_relevant_knowledge(
            user_id=user_id,
            query=request
        )
        
        # 3. 增强上下文
        enhanced_request = f"""
        请求: {request}
        
        相关历史记忆:
        {relevant_memories}
        
        相关知识:
        {relevant_knowledge}
        """
        
        # 4. 执行原有规划逻辑
        # ...
```

#### 9. 编写子阶段3.3测试

创建 `tests/unit/test_knowledge_graph.py`:

- 实体提取测试
- 关系提取测试
- 图谱构建测试
- 图谱推理测试

创建 `tests/integration/test_knowledge_integration.py`:

- 记忆到知识升级测试
- 知识图谱集成测试
- Agent知识增强测试

#### 10. 创建子阶段3.3演示脚本

创建 `scripts/demo_stage3_3.py`:

- 演示实体和关系提取
- 演示知识图谱构建
- 演示图谱查询和推理
- 演示记忆升级为知识
- 演示Agent知识增强

---

## 全阶段整合

### 1. 更新项目记忆文档

更新以下文件:

- `docs/memory/progress_tracking.md` - 标记阶段3完成
- `docs/memory/iteration_summary.md` - 添加阶段3总结
- `docs/memory/architecture_decisions.md` - 记录技术决策

### 2. 创建阶段3测试报告

创建 `docs/memory/stage3_test_report.md`:

- 单元测试结果
- 集成测试结果
- 性能测试结果
- 功能验证清单

### 3. 创建完整演示脚本

创建 `scripts/demo_stage3_complete.py`:

- 演示完整的记忆生命周期
- 演示语义检索
- 演示知识图谱构建和推理
- 演示与Agent系统的集成

### 4. 配置文件更新

更新 `config/config.yaml.example`:

```yaml
memory:
  # 短期记忆配置
  short_term:
    max_size: 100
    expire_hours: 24
  
  # 长期记忆配置
  long_term:
    importance_threshold: 0.6
    compression_enabled: true
  
  # 遗忘机制配置
  forgetting:
    enabled: true
    retention_threshold: 0.3
    check_interval_hours: 24

embedding:
  # 向量化模型配置
  model_name: "paraphrase-multilingual-MiniLM-L12-v2"
  cache_dir: "./data/cache/embeddings"
  dimension: 384

vector_store:
  # FAISS配置
  persist_dir: "./data/vectors/memory"
  save_interval: 100
  index_type: "IVFFlat"  # or "Flat"

knowledge_graph:
  # 知识图谱配置
  auto_build: true
  importance_threshold: 0.7
  entity_types: ["person", "product", "concept", "event"]
```

### 5. 依赖包更新

更新 `requirements.txt`:

```
sentence-transformers==2.2.2
faiss-cpu==1.7.4
networkx==3.1
numpy==1.24.3
```

---

## 验收标准

### 子阶段3.1验收

- [ ] 记忆能够自动分类为4种类型
- [ ] 重要性评分准确率 > 75%
- [ ] 记忆压缩保留关键信息 > 80%
- [ ] 遗忘机制正常工作，低价值记忆被清理
- [ ] 单元测试通过率 > 85%
- [ ] 集成测试全部通过

### 子阶段3.2验收

- [ ] 向量化服务正常工作
- [ ] FAISS索引构建和检索正常
- [ ] 持久化和加载功能正常
- [ ] 语义搜索准确率 > 70%
- [ ] 混合检索效果优于单一策略
- [ ] 检索响应时间 < 100ms

### 子阶段3.3验收

- [ ] 实体识别准确率 > 75%
- [ ] 关系提取准确率 > 70%
- [ ] 知识图谱构建成功
- [ ] 图谱查询和推理正常
- [ ] 记忆升级机制正常工作
- [ ] Agent知识增强效果明显

### 整体验收

- [ ] 所有子阶段测试全部通过
- [ ] 演示脚本成功运行
- [ ] 文档完整更新
- [ ] 与现有系统无缝集成
- [ ] 性能指标达标
- [ ] 代码质量良好（无严重linter错误）

---

## 预期成果

1. **完整的分层记忆系统**：短期、长期、情景、语义记忆全覆盖
2. **智能记忆管理**：自动分类、评分、压缩、遗忘
3. **高效语义检索**：基于FAISS的快速向量检索
4. **知识图谱构建**：从记忆自动提取知识
5. **Agent智能增强**：记忆和知识为Agent提供上下文
6. **完整的测试覆盖**：单元测试 + 集成测试 + 演示脚本
7. **详细的文档**：技术文档 + 测试报告 + 使用指南

---

## 注意事项

1. **向量化模型下载**：首次运行需要下载模型（约400MB），需联网
2. **FAISS性能**：大规模数据建议使用IVFFlat索引
3. **知识图谱规模**：控制图谱规模，避免过大影响性能
4. **LLM调用成本**：实体/关系提取会频繁调用LLM，注意成本控制
5. **持久化策略**：定期保存FAISS索引，避免数据丢失
6. **内存管理**：向量数据占用内存，注意监控

### To-dos

- [ ] 创建记忆核心模块结构和基础文件
- [ ] 实现记忆管理器 (MemoryManager)
- [ ] 实现记忆分类器 (MemoryClassifier)
- [ ] 实现重要性评分器 (ImportanceScorer)
- [ ] 实现记忆压缩器 (MemoryCompressor)
- [ ] 实现遗忘机制 (ForgettingMechanism)
- [ ] 创建记忆服务层 (MemoryService)
- [ ] 更新ContextBuilder集成记忆系统
- [ ] 编写子阶段3.1单元测试和集成测试
- [ ] 创建子阶段3.1演示脚本
- [ ] 创建向量化模块结构 (embedding + vectordb)
- [ ] 实现向量化服务 (EmbeddingService + SentenceTransformer)
- [ ] 实现FAISS向量存储 (MemoryVectorStore)
- [ ] 实现FAISS持久化 (FAISSPersister + MetadataManager)
- [ ] 更新MemoryManager集成向量检索
- [ ] 实现混合检索策略 (HybridRetriever)
- [ ] 编写子阶段3.2单元测试和集成测试
- [ ] 创建子阶段3.2演示脚本
- [ ] 创建知识图谱模块结构
- [ ] 实现实体提取器 (EntityExtractor)
- [ ] 实现关系提取器 (RelationExtractor)
- [ ] 实现知识图谱管理器 (KnowledgeGraphManager)
- [ ] 实现记忆升级器 (MemoryUpgrader)
- [ ] 实现图谱推理器 (GraphReasoner)
- [ ] 创建知识服务层 (KnowledgeService)
- [ ] 集成到现有Agent系统 (PlannerAgent + ExecutorAgent)
- [ ] 编写子阶段3.3单元测试和集成测试
- [ ] 创建子阶段3.3演示脚本
- [ ] 更新项目记忆文档 (progress_tracking + iteration_summary)
- [ ] 创建阶段3测试报告
- [ ] 创建完整演示脚本 (demo_stage3_complete.py)
- [ ] 更新配置文件和依赖包