import { StorageConfig } from '@/utils/storage/storage-config'

/** 演示版只记录版本号，不做升级提示 */
export function systemUpgrade(): void {
  localStorage.setItem(StorageConfig.VERSION_KEY, StorageConfig.CURRENT_VERSION)
}
