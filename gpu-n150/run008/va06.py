"""Private i915 build only, following the TL06 fence changes in fences06."""
import hashlib
from fences06 import MEDIA

ENGINES = '''// A successful DRM_IOCTL_I915_QUERY can still return a per-item error
// in signed length. Validate BOTH replies before exposing any instances.
static int mos_i915_read_engines(struct mos_bufmgr *bufmgr,
                                struct drm_i915_query_engine_info **out)
{
    if (!bufmgr || !out)
        return -EINVAL;

    *out = nullptr;
    const int fd = ((struct mos_bufmgr_gem *)bufmgr)->fd;
    struct drm_i915_query_item item = {};
    item.query_id = DRM_I915_QUERY_ENGINE_INFO;
    int ret = mos_gem_query_items(fd, &item, 1);
    if (ret)
        return ret;
    if (item.length < 0)
        return item.length;
    const size_t bytes = item.length;
    const size_t header = sizeof(struct drm_i915_query_engine_info);
    if (bytes < header)
        return -EIO;
    struct drm_i915_query_engine_info *reply =
        (struct drm_i915_query_engine_info *)calloc(1, bytes);
    if (!reply)
        return -ENOMEM;

    item.data_ptr = (uintptr_t)reply;
    ret = mos_gem_query_items(fd, &item, 1);
    if (!ret && item.length < 0)
        ret = item.length;
    if (!ret && ((size_t)item.length != bytes ||
                 reply->num_engines > (bytes - header) / sizeof(reply->engines[0])))
        ret = -EIO;
    if (ret) {
        free(reply);
        return ret;
    }
    *out = reply;
    return 0;
}

static int mos_bufmgr_query_engines_count(struct mos_bufmgr *bufmgr,
                                          unsigned int *nengine)
{
    if (!nengine)
        return -EINVAL;
    *nengine = 0;
    struct drm_i915_query_engine_info *engines = nullptr;
    int ret = mos_i915_read_engines(bufmgr, &engines);
    if (ret)
        return ret;
    *nengine = engines->num_engines;
    free(engines);
    return 0;
}

static int mos_bufmgr_query_engines(struct mos_bufmgr *bufmgr,
                                    __u16 engine_class, __u64 caps,
                                    unsigned int *nengine, void *engine_map)
{
    if (!nengine)
        return -EINVAL;
    const unsigned int capacity = *nengine;
    *nengine = 0;
    if (!engine_map)
        return -EINVAL;
    struct drm_i915_query_engine_info *engines = nullptr;
    int ret = mos_i915_read_engines(bufmgr, &engines);
    if (ret)
        return ret;

    // Filter into the private reply, then commit a complete result only.
    unsigned int count = 0;
    for (unsigned int i = 0; i < engines->num_engines; ++i) {
        const struct drm_i915_engine_info *engine = &engines->engines[i];
        if (engine->engine.engine_class != engine_class ||
            (caps & engine->capabilities) != caps)
            continue;
        if (count == capacity) {
            free(engines);
            return -ENOSPC;
        }
        engines->engines[count++].engine = engine->engine;
    }
    struct i915_engine_class_instance *ci =
        (struct i915_engine_class_instance *)engine_map;
    for (unsigned int i = 0; i < count; ++i)
        ci[i] = engines->engines[i].engine;
    *nengine = count;
    free(engines);
    return 0;
}

'''

SYSTEM_ENGINES = '''static int
mos_bufmgr_query_sys_engines(struct mos_bufmgr *bufmgr, MEDIA_SYSTEM_INFO* gfx_info)
{
    if (!bufmgr || !gfx_info)
        return -EINVAL;
    const bool need_vd = !gfx_info->VDBoxInfo.NumberOfVDBoxEnabled;
    const bool need_ve = !gfx_info->VEBoxInfo.NumberOfVEBoxEnabled;
    if (!need_vd && !need_ve)
        return 0;

    // Derive both counts and the VCS mask from a single validated snapshot.
    // Never leave a partial update for the next initialization attempt.
    struct drm_i915_query_engine_info *reply = nullptr;
    if (mos_i915_read_engines(bufmgr, &reply))
        return -ENODEV;
    uint32_t vd_count = 0, ve_count = 0, vd_mask = 0, ve_mask = 0;
    int ret = reply->num_engines ? 0 : -ENODEV;
    for (uint32_t i = 0; i < reply->num_engines; ++i) {
        const auto &engine = reply->engines[i].engine;
        const bool video = need_vd && engine.engine_class == I915_ENGINE_CLASS_VIDEO;
        if (!video && !(need_ve && engine.engine_class == I915_ENGINE_CLASS_VIDEO_ENHANCE))
            continue;
        // The paired i915 numbers instances per class. Both VCS and VECS fit
        // in 32 bits. Do not count a repeated instance as another engine.
        if (engine.engine_instance >= 32) {
            ret = -EOVERFLOW;
            break;
        }
        const uint32_t bit = 1U << engine.engine_instance;
        uint32_t &mask = video ? vd_mask : ve_mask;
        if (mask & bit) {
            ret = -EIO;
            break;
        }
        mask |= bit;
        if (video)
            ++vd_count;
        else
            ++ve_count;
    }
    free(reply);
    if (ret)
        return ret;

    // Respect the actual widths of the media driver's fields, including bitfields.
    decltype(gfx_info->VDBoxInfo) vd = {};
    decltype(gfx_info->VEBoxInfo) ve = {};
    vd.NumberOfVDBoxEnabled = vd_count;
    vd.Instances.VDBoxEnableMask = vd_mask;
    ve.NumberOfVEBoxEnabled = ve_count;
    if (vd.NumberOfVDBoxEnabled != vd_count || vd.Instances.VDBoxEnableMask != vd_mask ||
        ve.NumberOfVEBoxEnabled != ve_count)
        return -EOVERFLOW;

    if (need_vd) {
        gfx_info->VDBoxInfo.Instances.VDBoxEnableMask = vd.Instances.VDBoxEnableMask;
        gfx_info->VDBoxInfo.NumberOfVDBoxEnabled = vd.NumberOfVDBoxEnabled;
    }
    if (need_ve)
        gfx_info->VEBoxInfo.NumberOfVEBoxEnabled = ve.NumberOfVEBoxEnabled;
    return 0;
}

'''


def section(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a + len(start))]


def prime_import(old):
    # The file can already have a handle for this dma-buf. Reserve the userspace
    # wrapper first, never blindly close a possibly aliased handle on OOM.
    alloc = section(old, '    bo_gem = (struct mos_bo_gem *)calloc', '    /* Determine size')
    edits = [
        ('    int size = alloc_prime->size;', '''    struct mos_bo_gem *reserved = (struct mos_bo_gem *)calloc(1, sizeof(*reserved));
    if (!reserved)
        return nullptr;'''),
        ('    if (ret) {', '''    if (ret) {
        free(reserved);'''),
        ('            mos_gem_bo_reference(&bo_gem->bo);',
         '''            free(reserved);
            mos_gem_bo_reference(&bo_gem->bo);'''),
        (alloc, '    bo_gem = reserved;\n'),
        (section(old, '    ret = lseek(', '    bo_gem->bo.handle ='),
         '''    const off_t actual = lseek(prime_fd, 0, SEEK_END);
    const uint64_t bytes = actual > 0 ? (uint64_t)actual : (uint64_t)alloc_prime->size;
    // reloc_tree_size is a signed int. Refuse an unrepresentable aperture.
    if (!bytes || bytes > INT32_MAX)
        goto reject_import;
    bo_gem->bo.size = bytes;

'''),
        ('''    DRMLISTADDTAIL(&bo_gem->name_list, &bufmgr_gem->named);
    pthread_mutex_unlock(&bufmgr_gem->lock);

''', ''),
        ('''            mos_gem_bo_unreference(&bo_gem->bo);
            return nullptr;''', '''            goto reject_import;'''),
        ('''        mos_bo_set_softpin(&bo_gem->bo);
    }

    return &bo_gem->bo;''',
         '''        // The public softpin wrapper takes this same nonrecursive mutex.
        // Reserve the VA here, before publishing the name to another importer.
        if (!bo_gem->use_48b_address_range)
            goto reject_import;
        const uint64_t align = bufmgr_gem->softpin_va1Malign ? PAGE_SIZE_1M : PAGE_SIZE_64K;
        const uint64_t address = mos_gem_bo_vma_alloc(bufmgr, (enum mos_memory_zone)bo_gem->mem_region,
                                                      bytes, align);
        if (!address)
            goto reject_import;
        mos_gem_bo_set_softpin_offset(&bo_gem->bo, address);
    }
    DRMLISTADDTAIL(&bo_gem->name_list, &bufmgr_gem->named);
    pthread_mutex_unlock(&bufmgr_gem->lock);
    return &bo_gem->bo;

reject_import:
    // Only the new, unpublished handle reaches this point. No VA was acquired.
    struct drm_gem_close release = {};
    release.handle = handle;
    if (drmIoctl(bufmgr_gem->fd, DRM_IOCTL_GEM_CLOSE, &release))
        MOS_DBG("PRIME rollback: GEM_CLOSE failed for %u\\n", handle);
    free(bo_gem);
    pthread_mutex_unlock(&bufmgr_gem->lock);
    return nullptr;''')]
    result = old
    for before, after in edits:
        if result.count(before) != 1:
            raise ValueError('PRIME source drift '+repr(before))
        result = result.replace(before, after)
    return result


def apply(root, log, edit, *, after_cap9=False):
    path = root/MEDIA
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    expected = ('9d94f446dd54a5e21a2e33520be3143273d58965a7233283564e458877957a1b'
                if after_cap9 else
                '25893d106eb64f79ae8dc1efc4a8b7b12c5e584c1bc011d989f2b7da4a49d011')
    if sha != expected:
        raise ValueError('expected reviewed iHD source after fences06')
    text = path.read_text()
    engines = section(text, 'static int mos_bufmgr_query_engines_count(', 'static size_t mos_bufmgr_get_engine_class_size')
    system = section(text, 'static int\nmos_bufmgr_query_sys_engines(', 'void mos_gem_select_fixed_engine(')
    prime = section(text, 'static struct mos_linux_bo *\nmos_gem_bo_create_from_prime(', 'static int\nmos_gem_bo_export_to_prime(')
    edits = [(engines, ENGINES), (system, SYSTEM_ENGINES), (prime, prime_import(prime))]
    if not after_cap9:
        # Unified already checked all nine flags and the ADL-N PAT gate.
        for flag in ('has_bsd', 'has_blt', 'has_relaxed_fencing', 'has_wait_timeout', 'has_llc'):
            old = '*gp.value;' if flag == 'has_llc' else 'ret == 0;'
            name = 'bufmgr_gem->'+flag+' = '
            edits.append((name+old, name+'ret == 0 && *gp.value > 0;'))
    edits.append(('''        return busy.busy;
    } else {
        return false;
    }
    return (ret == 0 && busy.busy);''',
                  '''        return busy.busy;
    }
    // A failed poll never authorizes reuse of a decode surface.
    bo_gem->idle = false;
    return true;'''))
    edit(path, edits, log)
    return dict(before=sha, after=hashlib.sha256(path.read_bytes()).hexdigest())
