import { getMappingTableName, splitUserFileToTmtPath } from './constants'

describe('splitUserFileToTmtPath', () => {
  test('splits a container user-file path and strips .fmf', () => {
    expect(splitUserFileToTmtPath('/BASIL-API/api/user-files/2/tmt/tmt-dummy-test.fmf')).toEqual({
      repository: '/BASIL-API',
      relativePath: '/api/user-files/2/tmt/tmt-dummy-test'
    })
  })

  test('splits a local checkout user-file path and strips .fmf', () => {
    expect(splitUserFileToTmtPath('/Users/dev/BASIL/api/user-files/2/tmt/tmt-dummy-test.fmf')).toEqual({
      repository: '/Users/dev/BASIL',
      relativePath: '/api/user-files/2/tmt/tmt-dummy-test'
    })
  })

  test('keeps a non-fmf remainder unchanged', () => {
    expect(splitUserFileToTmtPath('/BASIL-API/api/user-files/2/notes.txt')).toEqual({
      repository: '/BASIL-API',
      relativePath: '/api/user-files/2/notes.txt'
    })
  })

  test('returns the full path as repository when /api/ is missing', () => {
    expect(splitUserFileToTmtPath('/tmp/outside.fmf')).toEqual({
      repository: '/tmp/outside.fmf',
      relativePath: ''
    })
  })

  test('handles an empty filepath', () => {
    expect(splitUserFileToTmtPath('')).toEqual({
      repository: '',
      relativePath: ''
    })
  })
})

describe('native mapping table names', () => {
  test.each([
    ['sw-requirement', 'sw_requirement_mapping_root'],
    ['test-specification', 'test_specification_mapping_root'],
    ['test-case', 'test_case_mapping_root'],
    ['document', 'document_mapping_root'],
    ['justification', 'justification_mapping_root']
  ])('uses the native table for a direct %s mapping', (type, table) => {
    expect(getMappingTableName(type, 'api')).toBe(table)
  })

  test.each([
    ['test-case', 'sw-requirement', 'test_case_mapping_sw_requirement'],
    ['test-case', 'test-specification', 'test_case_mapping_test_specification'],
    ['document', 'document', 'document_mapping_document']
  ])('preserves nested %s to %s table identities', (type, parent, table) => {
    expect(getMappingTableName(type, parent)).toBe(table)
  })
})
